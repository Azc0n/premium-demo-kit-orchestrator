import Foundation
import Darwin
import ObjectiveC

// TEMPORARY, not to be committed: a footprint breakdown printed to stdout when the app is launched with
// TG_MEMORY_REPORT=1 (`devicectl device process launch --console -e '{"TG_MEMORY_REPORT":"1"}'`).
func temporaryStartMemoryReport() {
    guard ProcessInfo.processInfo.environment["TG_MEMORY_REPORT"] == "1" else {
        return
    }
    for delay in [3.0, 12.0, 20.0] {
        DispatchQueue.global(qos: .utility).asyncAfter(deadline: .now() + delay) {
            temporaryPrintMemoryReport(label: "t=\(Int(delay))s")
            if delay == 12.0 {
                temporaryPrintHeapCensus()
            }
        }
    }
}

private func temporaryPrintMemoryReport(label: String) {
    var vi = task_vm_info_data_t()
    var count = mach_msg_type_number_t(MemoryLayout<task_vm_info_data_t>.size / MemoryLayout<natural_t>.size)
    let kr = withUnsafeMutablePointer(to: &vi) { pointer in
        pointer.withMemoryRebound(to: integer_t.self, capacity: Int(count)) { reboundPointer in
            task_info(mach_task_self_, task_flavor_t(TASK_VM_INFO), reboundPointer, &count)
        }
    }
    let mb: (UInt64) -> String = { String(format: "%.1f", Double($0) / 1048576.0) }
    let smb: (Int64) -> String = { String(format: "%.1f", Double($0) / 1048576.0) }
    var lines: [String] = []
    if kr == KERN_SUCCESS {
        lines.append("footprint=\(mb(vi.phys_footprint)) peak=\(smb(vi.ledger_phys_footprint_peak)) internal=\(mb(vi.internal)) compressed=\(mb(vi.compressed)) external=\(mb(vi.external)) resident=\(mb(vi.resident_size))")
        lines.append("purgeable_nonvolatile=\(smb(vi.ledger_purgeable_nonvolatile)) purgeable_nv_compressed=\(smb(vi.ledger_purgeable_novolatile_compressed)) purgeable_volatile=\(smb(vi.ledger_purgeable_volatile))")
        lines.append("graphics_footprint=\(smb(vi.ledger_tag_graphics_footprint)) graphics_footprint_compressed=\(smb(vi.ledger_tag_graphics_footprint_compressed)) graphics_nofootprint=\(smb(vi.ledger_tag_graphics_nofootprint)) media_footprint=\(smb(vi.ledger_tag_media_footprint)) neural_footprint=\(smb(vi.ledger_tag_neural_footprint)) network_nonvolatile=\(smb(vi.ledger_tag_network_nonvolatile))")
    }

    var dirty = [UInt64](repeating: 0, count: 256)
    var swapped = [UInt64](repeating: 0, count: 256)
    var resident = [UInt64](repeating: 0, count: 256)
    var regions = [Int](repeating: 0, count: 256)
    var address: vm_address_t = 0
    var size: vm_size_t = 0
    var depth: natural_t = 0
    let pageSize = UInt64(vm_kernel_page_size)
    while true {
        var info = vm_region_submap_info_data_64_t()
        var infoCount = mach_msg_type_number_t(MemoryLayout<vm_region_submap_info_data_64_t>.size / MemoryLayout<natural_t>.size)
        let result = withUnsafeMutablePointer(to: &info) { pointer in
            pointer.withMemoryRebound(to: integer_t.self, capacity: Int(infoCount)) { reboundPointer in
                vm_region_recurse_64(mach_task_self_, &address, &size, &depth, reboundPointer, &infoCount)
            }
        }
        if result != KERN_SUCCESS {
            break
        }
        if info.is_submap != 0 {
            depth += 1
            continue
        }
        let tag = Int(info.user_tag & 0xff)
        dirty[tag] += UInt64(info.pages_dirtied) * pageSize
        swapped[tag] += UInt64(info.pages_swapped_out) * pageSize
        resident[tag] += UInt64(info.pages_resident) * pageSize
        regions[tag] += 1
        address += size
    }
    var tagLines: [(UInt64, String)] = []
    for tag in 0 ..< 256 where dirty[tag] + swapped[tag] + resident[tag] > 0 {
        tagLines.append((dirty[tag] + swapped[tag], "tag \(tag): dirty=\(mb(dirty[tag])) swapped=\(mb(swapped[tag])) resident=\(mb(resident[tag])) regions=\(regions[tag])"))
    }
    tagLines.sort(by: { $0.0 > $1.0 })
    lines.append(contentsOf: tagLines.prefix(30).map { $0.1 })
    print("TGMEM [\(label)]\n" + lines.map { "TGMEM   " + $0 }.joined(separator: "\n"))
}

// A census of the malloc heap by class, as `heap` does from outside: every in-use block, grouped by its isa when that is
// a registered class, otherwise by size. The zones are locked while they are walked, so nothing in the walk allocates.
private struct TemporaryCensusContext {
    var classes: UnsafeMutablePointer<UInt>
    var classCount: Int
    var keys: UnsafeMutablePointer<UInt>
    var counts: UnsafeMutablePointer<UInt>
    var bytes: UnsafeMutablePointer<UInt>
    var capacity: Int
    var totalBytes: UInt
    var totalCount: UInt
}

private let temporaryReader: @convention(c) (task_t, vm_address_t, vm_size_t, UnsafeMutablePointer<UnsafeMutableRawPointer?>?) -> kern_return_t = { _, address, _, local in
    local?.pointee = UnsafeMutableRawPointer(bitPattern: address)
    return KERN_SUCCESS
}

private let temporaryRecorder: @convention(c) (task_t, UnsafeMutableRawPointer?, UInt32, UnsafeMutablePointer<vm_range_t>?, UInt32) -> Void = { _, contextPointer, _, ranges, rangeCount in
    guard let contextPointer, let ranges else {
        return
    }
    let context = contextPointer.assumingMemoryBound(to: TemporaryCensusContext.self)
    for i in 0 ..< Int(rangeCount) {
        let range = ranges[i]
        let size = UInt(range.size)
        context.pointee.totalBytes += size
        context.pointee.totalCount += 1
        var key: UInt = (1 << 63) | (size <= 256 ? (size + 15) / 16 * 16 : (size <= 4096 ? (size + 255) / 256 * 256 : (size + 16383) / 16384 * 16384))
        if size >= 16, let pointer = UnsafeRawPointer(bitPattern: range.address) {
            let isa = pointer.load(as: UInt.self) & 0x007ffffffffffff8
            var low = 0
            var high = context.pointee.classCount - 1
            while low <= high {
                let mid = (low + high) / 2
                let value = context.pointee.classes[mid]
                if value == isa {
                    key = isa
                    break
                } else if value < isa {
                    low = mid + 1
                } else {
                    high = mid - 1
                }
            }
        }
        var slot = Int((key &* 0x9E3779B97F4A7C15) >> 48) % context.pointee.capacity
        while true {
            if context.pointee.keys[slot] == key {
                break
            }
            if context.pointee.keys[slot] == 0 {
                context.pointee.keys[slot] = key
                break
            }
            slot = (slot + 1) % context.pointee.capacity
        }
        context.pointee.counts[slot] += 1
        context.pointee.bytes[slot] += size
    }
}

private func temporaryPrintHeapCensus() {
    var classCount: UInt32 = 0
    guard let classList = objc_copyClassList(&classCount) else {
        return
    }
    let classes = UnsafeMutablePointer<UInt>.allocate(capacity: Int(classCount))
    let rawClassList = UnsafeMutableRawPointer(classList).assumingMemoryBound(to: UInt.self)
    for i in 0 ..< Int(classCount) {
        classes[i] = rawClassList[i]
    }
    var sortedClasses = UnsafeMutableBufferPointer(start: classes, count: Int(classCount))
    sortedClasses.sort()

    let capacity = 1 << 16
    var context = TemporaryCensusContext(
        classes: classes,
        classCount: Int(classCount),
        keys: UnsafeMutablePointer<UInt>.allocate(capacity: capacity),
        counts: UnsafeMutablePointer<UInt>.allocate(capacity: capacity),
        bytes: UnsafeMutablePointer<UInt>.allocate(capacity: capacity),
        capacity: capacity,
        totalBytes: 0,
        totalCount: 0
    )
    context.keys.initialize(repeating: 0, count: capacity)
    context.counts.initialize(repeating: 0, count: capacity)
    context.bytes.initialize(repeating: 0, count: capacity)

    var zoneAddresses: UnsafeMutablePointer<vm_address_t>?
    var zoneCount: UInt32 = 0
    guard malloc_get_all_zones(mach_task_self_, temporaryReader, &zoneAddresses, &zoneCount) == KERN_SUCCESS, let zoneAddresses else {
        return
    }
    var zones: [UnsafeMutablePointer<malloc_zone_t>] = []
    for i in 0 ..< Int(zoneCount) {
        if let zone = UnsafeMutablePointer<malloc_zone_t>(bitPattern: zoneAddresses[i]) {
            zones.append(zone)
        }
    }
    zones.reserveCapacity(zones.count)
    let start = CFAbsoluteTimeGetCurrent()
    withUnsafeMutablePointer(to: &context) { contextPointer in
        for zone in zones {
            guard let introspect = zone.pointee.introspect, let enumerator = introspect.pointee.enumerator else {
                continue
            }
            introspect.pointee.force_lock?(zone)
            let _ = enumerator(mach_task_self_, contextPointer, UInt32(MALLOC_PTR_IN_USE_RANGE_TYPE), vm_address_t(UInt(bitPattern: zone)), temporaryReader, temporaryRecorder)
            introspect.pointee.force_unlock?(zone)
        }
    }
    let elapsed = CFAbsoluteTimeGetCurrent() - start

    var rows: [(UInt, UInt, UInt)] = []
    for slot in 0 ..< capacity where context.keys[slot] != 0 {
        rows.append((context.bytes[slot], context.counts[slot], context.keys[slot]))
    }
    rows.sort(by: { $0.0 > $1.0 })
    var lines: [String] = ["heap in use: \(String(format: "%.1f", Double(context.totalBytes) / 1048576.0)) MB in \(context.totalCount) blocks, \(zones.count) zones, walked in \(String(format: "%.2f", elapsed)) s"]
    for (bytes, count, key) in rows.prefix(60) {
        let name: String
        if key & (1 << 63) != 0 {
            name = "non-object ~\(key & ~(1 << 63)) B"
        } else if let pointer = UnsafeRawPointer(bitPattern: key) {
            let cls: AnyClass = unsafeBitCast(pointer, to: AnyClass.self)
            name = String(cString: class_getName(cls))
        } else {
            name = "?"
        }
        lines.append(String(format: "%8.2f MB %8lu  ", Double(bytes) / 1048576.0, count) + name)
    }
    print("TGMEM [census]\n" + lines.map { "TGMEM   " + $0 }.joined(separator: "\n"))
}
