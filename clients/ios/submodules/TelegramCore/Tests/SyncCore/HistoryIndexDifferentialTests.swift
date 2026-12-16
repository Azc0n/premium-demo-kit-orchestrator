import XCTest
import Postbox
@testable import TelegramCore

/// Differential test 5 (phase C1 of the one two-way sync machine, design §7.5): the Lean history store (`HStore`,
/// `SyncCore/Model/HistoryWorld.lean`, run by `Model/HoleStoreRun.lean`) against Postbox's message history hole index
/// and anchor. Seeded random operations on one chat, each one Postbox transaction through the `Transaction` operation or
/// the TelegramCore helper the host uses; after every operation the chat's canonical text (its stored ids, its anchor,
/// the ids under a hole of the main history, of each of Postbox's thirteen tags, of two threads' own spaces and of each
/// thread × tag space, the threads' fill marks, and in a user chat each of two custom tags' spaces (Saved Messages'
/// reaction tags: in the whole chat and each thread, with and without each tag), over ids 1…200) is the Lean store's.
/// Messages are dated by id but one id in three, imported: dated below an older id's, which sets a space keyed by date
/// (every one but the main history) apart from its order by id (the model has no dates: Postbox reads a space's newest by
/// id, Task 8 of the C4a.2 plan); half the fills start just above a stored id of their space, where that read matters. A
/// disagreement is fixed in `HStore` unless it is Postbox's defect. Every seed runs twice: once with
/// Postbox's Swift rules (checked against the Lean index's decisions, `.checked`, on the targets that run `.checked`),
/// once with the proved Lean index deciding every rule of the chat (`PostboxIndexRules`); and once more with the two
/// alternating at random per op over one database, the Postbox reopened at each change, as the app and the notification
/// extension may open it under different rules (`testRuleSetsAlternateOverOneDatabase`).
final class HistoryIndexDifferentialTests: XCTestCase {
    private static let n: Int32 = 200
    /// Two topics' ids and a Saved Messages sublist's (a peer id: beyond Int32).
    private static let threads: [Int64] = [11, 12, (1 << 40) + 3]
    /// The custom tags a user chat's messages carry (the model's ids), each one reaction tag.
    private static let customs: [UInt64] = [0, 1]
    private static let customReactions: [String] = ["👍", "❤"]

    /// The model's custom tag `custom` as Postbox keys it.
    private static func customTag(_ custom: UInt64) -> MemoryBuffer {
        return ReactionsMessageAttribute.messageTag(reaction: .builtin(HistoryIndexDifferentialTests.customReactions[Int(custom)]))
    }

    /// A message's custom tags as its attributes carry them (tag reactions, chosen).
    private static func customTagAttributes(_ custom: [UInt64]) -> [MessageAttribute] {
        if custom.isEmpty {
            return []
        }
        let reactions = custom.enumerated().map { index, c in
            MessageReaction(value: .builtin(HistoryIndexDifferentialTests.customReactions[Int(c)]), count: 1, chosenOrder: index)
        }
        return [ReactionsMessageAttribute(canViewList: false, isTags: true, reactions: reactions, recentPeers: [], topPeers: [])]
    }

    /// What a seed may draw beyond the ops every model move covers: a §4.9 case stays off here until its task has made
    /// the model take it (C4a.2's ledger, "Known differences").
    private enum HoleOpKind: Hashable {
        /// An in-order batch holding an id stored before (§4.9: "An id stored again in order").
        case redeliveredInOrder
        /// A dialog's top that is stored already.
        case upperStoredTop
    }

    private static let enabledOps: Set<HoleOpKind> = [.redeliveredInOrder, .upperStoredTop]

    /// How often each `HoleOpKind` was drawn over the run (a draw kind on but never drawn tests nothing).
    private static var drawn: [HoleOpKind: Int] = [:]

    /// One of the threads.
    private static func randomThread(_ rng: inout Rng) -> UInt64 {
        return UInt64(HistoryIndexDifferentialTests.threads[Int(rng.below(UInt64(HistoryIndexDifferentialTests.threads.count)))])
    }

    private var fixture: StateSyncFixture!

    override func setUpWithError() throws {
        try super.setUpWithError()
        self.fixture = try StateSyncFixture(name: "history-index")
    }

    override func tearDown() {
        if let fixture = self.fixture {
            XCTAssertTrue(fixture.close(), "the Postbox was still retained at close")
        }
        self.fixture = nil
        super.tearDown()
    }

    /// SplitMix64, as the model's `Rng`.
    private struct Rng {
        var state: UInt64

        mutating func below(_ n: UInt64) -> UInt64 {
            self.state = self.state &+ 0x9E3779B97F4A7C15
            var z = self.state
            z = (z ^ (z >> 30)) &* 0xBF58476D1CE4E5B9
            z = (z ^ (z >> 27)) &* 0x94D049BB133111EB
            z = z ^ (z >> 31)
            return n == 0 ? 0 : z % n
        }
    }

    /// The seed's thirteen hole tags as the model names them: each `MessageTags` bit (`MessageTags.all`).
    private static let tagBits: [UInt64] = [1, 2, 4, 8, 16, 64, 128, 256, 512, 1024, 4096, 8192, 16384]

    /// The tag of the model's tag `bit`.
    private static func messageTag(_ tag: UInt64) -> MessageTags {
        return MessageTags(rawValue: UInt32(tag))
    }

    /// The model's space `(thread, tag, custom)` as Postbox addresses it.
    private static func space(thread: UInt64, tag: UInt64, custom: UInt64) -> (threadId: Int64?, space: MessageHistoryHoleOperationSpace) {
        if custom != 0 {
            return (thread == 0 ? nil : Int64(thread), .customTag(HistoryIndexDifferentialTests.customTag(custom - 1), tag == 0 ? nil : HistoryIndexDifferentialTests.messageTag(tag)))
        }
        if thread != 0 {
            return (Int64(thread), tag == 0 ? .everywhere : .tag(HistoryIndexDifferentialTests.messageTag(tag)))
        }
        return (nil, tag == 0 ? .everywhere : .tag(HistoryIndexDifferentialTests.messageTag(tag)))
    }

    /// A message's date: rising with its id, but for an imported one (`dates`), dated below an older id's.
    private static func date(_ id: UInt64, dates: [UInt64: Int32]) -> Int32 {
        return dates[id] ?? 1_000_000 + Int32(id) * 10
    }

    private static func message(_ m: SyncModelHoleMsg, peerId: PeerId, dates: [UInt64: Int32]) -> StoreMessage {
        let tags = MessageTags(rawValue: UInt32(m.tags))
        // Postbox orders a chat's spaces by date, the model by id: imported history is where the two differ.
        return StoreMessage(id: MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: Int32(m.id)), customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: m.thread == 0 ? nil : Int64(m.thread), timestamp: HistoryIndexDifferentialTests.date(m.id, dates: dates), flags: [.Incoming], tags: tags, globalTags: [], localTags: [], forwardInfo: nil, authorId: peerId, text: "m\(m.id)", attributes: HistoryIndexDifferentialTests.customTagAttributes(m.custom), media: [])
    }

    /// Imported history: one id in three (above 1) dated just below an older id's, one date per id for the whole seed (a
    /// re-store keeps it). Drawn from a generator of its own, so a seed's ops are the ones it drew without dates.
    private static func randomDates(seed: UInt64) -> [UInt64: Int32] {
        var rng = Rng(state: seed ^ 0xDA7E_DA7E_DA7E_DA7E)
        var dates: [UInt64: Int32] = [:]
        for id in UInt64(2) ... UInt64(HistoryIndexDifferentialTests.n) where rng.below(3) == 0 {
            let older = 1 + rng.below(id - 1)
            dates[id] = 1_000_000 + Int32(older) * 10 - 5
        }
        return dates
    }

    /// Each id's spaces, fixed for the seed: a thread at most (of `threads`, together half the ids), each of the thirteen
    /// tags one time in four, in a user chat each custom tag one time in four (a channel's messages have none).
    private static func randomMessages(_ rng: inout Rng, channel: Bool) -> [SyncModelHoleMsg] {
        return (1 ... UInt64(HistoryIndexDifferentialTests.n)).map { id in
            let thread: UInt64 = rng.below(2) == 0 ? HistoryIndexDifferentialTests.randomThread(&rng) : 0
            var tags: UInt64 = 0
            for bit in HistoryIndexDifferentialTests.tagBits where rng.below(4) == 0 {
                tags |= bit
            }
            return SyncModelHoleMsg(id: id, thread: thread, tags: tags, custom: HistoryIndexDifferentialTests.randomCustom(&rng, channel: channel))
        }
    }

    /// A message's custom tags: in a user chat each one time in four, none in a channel.
    private static func randomCustom(_ rng: inout Rng, channel: Bool) -> [UInt64] {
        if channel {
            return []
        }
        return HistoryIndexDifferentialTests.customs.filter { _ in rng.below(4) == 0 }
    }

    /// A range of a few ids inside `1…n`.
    private static func randomRange(_ rng: inout Rng) -> (UInt64, UInt64) {
        let n = UInt64(HistoryIndexDifferentialTests.n)
        let lo = 1 + rng.below(n)
        return (lo, min(n, lo + rng.below(10)))
    }

    /// One of the thirteen tags.
    private static func randomTag(_ rng: inout Rng) -> UInt64 {
        return HistoryIndexDifferentialTests.tagBits[Int(rng.below(UInt64(HistoryIndexDifferentialTests.tagBits.count)))]
    }

    /// One space: a thread's own, a tag's, a thread's tag space (a topic's media tab, one time in four) or the main
    /// history; in a user chat one time in three a custom tag's (in the whole chat or a thread, with a tag or without).
    /// Whether `m` lies in the space of `thread`, `tag` and `custom` (each 0 for none; `custom` the model's id + 1).
    private static func inSpace(_ m: SyncModelHoleMsg, thread: UInt64, tag: UInt64, custom: UInt64) -> Bool {
        if custom != 0 {
            return m.custom.contains(custom - 1) && (thread == 0 || m.thread == thread) && (tag == 0 || m.tags & tag != 0)
        }
        if thread != 0 {
            return m.thread == thread && (tag == 0 || m.tags & tag != 0)
        }
        if tag != 0 {
            return m.tags & tag != 0
        }
        return true
    }

    private static func randomSpace(_ rng: inout Rng, channel: Bool) -> (thread: UInt64, tag: UInt64, custom: UInt64) {
        if !channel, rng.below(3) == 0 {
            let custom = 1 + HistoryIndexDifferentialTests.customs[Int(rng.below(UInt64(HistoryIndexDifferentialTests.customs.count)))]
            let thread: UInt64 = rng.below(2) == 0 ? HistoryIndexDifferentialTests.randomThread(&rng) : 0
            let tag: UInt64 = rng.below(2) == 0 ? HistoryIndexDifferentialTests.randomTag(&rng) : 0
            return (thread, tag, custom)
        }
        if rng.below(4) == 0 {
            return (HistoryIndexDifferentialTests.randomThread(&rng), HistoryIndexDifferentialTests.randomTag(&rng), 0)
        }
        switch rng.below(3) {
        case 0:
            return (HistoryIndexDifferentialTests.randomThread(&rng), 0, 0)
        case 1:
            return (0, HistoryIndexDifferentialTests.randomTag(&rng), 0)
        default:
            return (0, 0, 0)
        }
    }

    /// An op; never one that stores an id stored before (`used`) and deleted since (a fill's page may hold stored ids, an
    /// out-of-order store a stored id, an in-order batch one when `.redeliveredInOrder` is on, a dialog's top one when
    /// `.upperStoredTop` is).
    private static func randomOp(_ rng: inout Rng, messages: inout [SyncModelHoleMsg], channel: Bool, used: inout Set<UInt64>, stored: inout Set<UInt64>) -> SyncModelHoleOp {
        let n = UInt64(HistoryIndexDifferentialTests.n)
        let fresh = (1 ... n).filter { !used.contains($0) }
        while true {
            switch rng.below(48) {
            case 0 ..< 4:
                guard !fresh.isEmpty else {
                    continue
                }
                let id = fresh[Int(rng.below(UInt64(fresh.count)))]
                used.insert(id)
                stored.insert(id)
                return .random(id: id)
            case 4 ..< 7:
                guard !fresh.isEmpty else {
                    continue
                }
                var ids = Set<UInt64>()
                for _ in 0 ... rng.below(3) {
                    ids.insert(fresh[Int(rng.below(UInt64(fresh.count)))])
                }
                if HistoryIndexDifferentialTests.enabledOps.contains(.redeliveredInOrder), !stored.isEmpty, rng.below(4) == 0 {
                    let candidates = stored.sorted()
                    ids.insert(candidates[Int(rng.below(UInt64(candidates.count)))])
                    HistoryIndexDifferentialTests.drawn[.redeliveredInOrder, default: 0] += 1
                }
                used.formUnion(ids)
                stored.formUnion(ids)
                return .inOrder(ids: ids.sorted())
            case 7 ..< 9:
                if HistoryIndexDifferentialTests.enabledOps.contains(.upperStoredTop), !stored.isEmpty, rng.below(4) == 0 {
                    let candidates = stored.sorted()
                    HistoryIndexDifferentialTests.drawn[.upperStoredTop, default: 0] += 1
                    return .upper(top: candidates[Int(rng.below(UInt64(candidates.count)))])
                }
                guard !fresh.isEmpty else {
                    continue
                }
                let id = fresh[Int(rng.below(UInt64(fresh.count)))]
                used.insert(id)
                stored.insert(id)
                return .upper(top: id)
            case 9 ..< 11:
                let (lo, hi) = randomRange(&rng)
                return .holeEvery(lo: lo, hi: hi)
            case 11 ..< 13:
                let sp = randomSpace(&rng, channel: channel)
                let (lo, hi) = randomRange(&rng)
                return .addHole(thread: sp.thread, tag: sp.tag, custom: sp.custom, lo: lo, hi: hi)
            case 13 ..< 16:
                let sp = randomSpace(&rng, channel: channel)
                let (lo, hi) = randomRange(&rng)
                return .removeHole(thread: sp.thread, tag: sp.tag, custom: sp.custom, lo: lo, hi: hi)
            case 16 ..< 18:
                let candidates = stored.sorted()
                let id = candidates.isEmpty ? 1 + rng.below(n) : candidates[Int(rng.below(UInt64(candidates.count)))]
                stored.remove(id)
                return .delete(id: id)
            case 18:
                return .setAnchor(set: rng.below(4) != 0, anchor: 1 + rng.below(n))
            case 19:
                return .fillToTop(n: 1 + rng.below(n))
            case 20:
                return .dialogAnchor(top: 1 + rng.below(n))
            case 26 ..< 30:
                // A message stored again out of order (a reply target's, a pinned message's refetch): Postbox holes
                // nothing below a message it had (`preexisting`).
                guard !stored.isEmpty else {
                    continue
                }
                let candidates = stored.sorted()
                return .random(id: candidates[Int(rng.below(UInt64(candidates.count)))])
            case 30 ..< 34:
                // A batch stored out of order in one transaction (reply targets fetched together): 2–5 ids, stored ones
                // and repeats among them.
                let candidates = fresh + stored.sorted()
                guard !candidates.isEmpty else {
                    continue
                }
                var ids: [UInt64] = []
                for _ in 0 ..< 2 + Int(rng.below(4)) {
                    ids.append(candidates[Int(rng.below(UInt64(candidates.count)))])
                }
                used.formUnion(ids)
                stored.formUnion(ids)
                return .randomBatch(ids: ids)
            case 34 ..< 39:
                // A range delete (`deleteMessagesInRange`: a history's available minimum, a cleared range): the stored ids
                // there go, nothing is holed; the range's ids are not stored again.
                let (lo, hi) = randomRange(&rng)
                used.formUnion(lo ... hi)
                stored.subtract(lo ... hi)
                return .deleteRange(lo: lo, hi: hi)
            case 39 ..< 42:
                // A retag (P5 of the C4a.2 plan: a pin, an unpin, an edit, a reaction tag on a saved message), its thread
                // kept: mostly a stored message, else any id (Postbox writes nothing for one it does not hold); its new
                // tags each of the thirteen one time in four, its custom tags as a message's are drawn. Later ops see the
                // new tags, as the model's config does.
                let candidates = stored.sorted()
                let id = !candidates.isEmpty && rng.below(4) != 0 ? candidates[Int(rng.below(UInt64(candidates.count)))] : 1 + rng.below(n)
                var tags: UInt64 = 0
                for bit in HistoryIndexDifferentialTests.tagBits where rng.below(4) == 0 {
                    tags |= bit
                }
                let custom = HistoryIndexDifferentialTests.randomCustom(&rng, channel: channel)
                messages[Int(id) - 1] = SyncModelHoleMsg(id: id, thread: messages[Int(id) - 1].thread, tags: tags, custom: custom)
                return .retag(id: id, tags: tags, custom: custom)
            case 42:
                // The interactive clear (P3 of the C4a.2 plan, `clearHistoryToTop`), at the newest stored id or above it, as
                // the host's top is: every stored id goes, every space's holes up to the top, the anchor rises to it. No
                // cleared id is stored again.
                let top = max(stored.max() ?? 0, 1 + rng.below(n))
                used.formUnion(stored)
                stored.removeAll()
                return .clearTo(top: top)
            case 43:
                // A chat's clear claiming nothing (a deleted private chat, a left group): `[1, hi]` holed in every space.
                used.formUnion(stored)
                stored.removeAll()
                return .clearChat
            case 44:
                // A thread's clear claiming nothing (a cleared topic): its stored messages go, holed where they lay.
                let th = HistoryIndexDifferentialTests.randomThread(&rng)
                stored = stored.filter { messages[Int($0) - 1].thread != th }
                return .clearThread(th: th)
            case 47:
                // A sent message taking its id in place (Task 7 of the C4a.2 plan, P2): a fresh id, sequenced or, one time
                // in four, without the send's pts (stored out of order); one time in five a stored id instead (the copy
                // merges into it, nothing written).
                if !stored.isEmpty, rng.below(5) == 0 {
                    let candidates = stored.sorted()
                    return .sentInPlace(id: candidates[Int(rng.below(UInt64(candidates.count)))], sequenced: rng.below(2) == 0)
                }
                guard !fresh.isEmpty else {
                    continue
                }
                let id = fresh[Int(rng.below(UInt64(fresh.count)))]
                used.insert(id)
                stored.insert(id)
                return .sentInPlace(id: id, sequenced: rng.below(4) != 0)
            case 45, 46:
                // A history's start (Task 6 of the C4a.2 plan, `markHistoryStart`): a topic's one time in two, else the
                // chat's, at any id.
                let th: UInt64 = rng.below(2) == 0 ? HistoryIndexDifferentialTests.randomThread(&rng) : 0
                return .historyStart(th: th, id: 1 + rng.below(n))
            case 24, 25:
                // A read of a thread's tag space (a topic's media tab opened), in a user chat one time in two a custom
                // tag's space with a tag (in the whole chat or a thread): seeds it if it was not.
                if !channel, rng.below(2) == 0 {
                    let custom = 1 + HistoryIndexDifferentialTests.customs[Int(rng.below(UInt64(HistoryIndexDifferentialTests.customs.count)))]
                    let thread: UInt64 = rng.below(2) == 0 ? HistoryIndexDifferentialTests.randomThread(&rng) : 0
                    return .seed(thread: thread, tag: HistoryIndexDifferentialTests.randomTag(&rng), custom: custom)
                }
                return .seed(thread: HistoryIndexDifferentialTests.randomThread(&rng), tag: HistoryIndexDifferentialTests.randomTag(&rng), custom: 0)
            default:
                // A fill of one space over a few ids: its page some of the space's ids there (fresh or stored), the
                // confirmation's gone (a private chat's only) some stored ids of the space there it left out, the space's
                // proven top at the send nothing or any id.
                let sp = randomSpace(&rng, channel: channel)
                var (lo, hi) = randomRange(&rng)
                let current = messages
                let inSpace: (UInt64) -> Bool = { id in
                    HistoryIndexDifferentialTests.inSpace(current[Int(id) - 1], thread: sp.thread, tag: sp.tag, custom: sp.custom)
                }
                // Half the fills start just above a stored id of their space, where the space's floor below the page and
                // its newest id (I-2's) are read.
                let members = stored.filter(inSpace).sorted()
                if !members.isEmpty, rng.below(2) == 0 {
                    lo = min(n, members[Int(rng.below(UInt64(members.count)))] + 2 + rng.below(4))
                    hi = min(n, lo + rng.below(10))
                }
                var page: [UInt64] = []
                for id in lo ... hi where inSpace(id) && (!used.contains(id) || stored.contains(id)) {
                    if rng.below(2) == 0 {
                        page.append(id)
                    }
                }
                var gone: [UInt64] = []
                if !channel {
                    for id in stored.sorted() where lo <= id && id <= hi && inSpace(id) && !page.contains(id) {
                        if rng.below(2) == 0 {
                            gone.append(id)
                        }
                    }
                }
                used.formUnion(page)
                stored.formUnion(page)
                stored.subtract(gone)
                let sent = rng.below(2) == 0 ? 0 : 1 + rng.below(n)
                return .fill(thread: sp.thread, tag: sp.tag, custom: sp.custom, page: page, gone: gone, lo: lo, hi: hi, sent: sent)
            }
        }
    }

    /// The reads that write (a chat's first hole read seeds its hole index, a thread's too; the first anchor read stores
    /// the seed's initial anchor), done once before the ops, so every read after them is pure.
    private func setUp(peerId: PeerId) {
        let _ = self.fixture.transaction { transaction -> Void in
            let _ = transaction.getHoles(peerId: peerId, threadId: nil, namespace: Namespaces.Message.Cloud, space: .everywhere, in: 1 ... HistoryIndexDifferentialTests.n)
            let _ = transaction.getMessageHistoryAnchor(peerId: peerId, namespace: Namespaces.Message.Cloud)
            for threadId in HistoryIndexDifferentialTests.threads {
                let _ = transaction.getHoles(peerId: peerId, threadId: threadId, namespace: Namespaces.Message.Cloud, space: .everywhere, in: 1 ... HistoryIndexDifferentialTests.n)
            }
        }
    }

    private func apply(_ op: SyncModelHoleOp, peerId: PeerId, messages: [SyncModelHoleMsg]) {
        let namespace = Namespaces.Message.Cloud
        let dates = self.dates
        let store: (UInt64) -> StoreMessage = { id in
            HistoryIndexDifferentialTests.message(messages[Int(id) - 1], peerId: peerId, dates: dates)
        }
        let _ = self.fixture.transaction { transaction -> Void in
            switch op {
            case let .random(id):
                let _ = transaction.addMessages([store(id)], location: .Random)
            case let .randomBatch(ids):
                let _ = transaction.addMessages(ids.map(store), location: .Random)
            case let .inOrder(ids):
                let _ = transaction.addMessages(ids.map(store), location: .InOrder)
            case let .upper(top):
                let _ = transaction.addMessages([store(top)], location: .UpperHistoryBlock)
            case let .holeEvery(lo, hi):
                transaction.addHoleInEverySpace(peerId: peerId, namespace: namespace, range: Int32(lo) ... Int32(hi))
            case let .addHole(thread, tag, custom, lo, hi):
                let sp = HistoryIndexDifferentialTests.space(thread: thread, tag: tag, custom: custom)
                transaction.addHole(peerId: peerId, threadId: sp.threadId, namespace: namespace, space: sp.space, range: Int32(lo) ... Int32(hi))
            case let .removeHole(thread, tag, custom, lo, hi):
                let sp = HistoryIndexDifferentialTests.space(thread: thread, tag: tag, custom: custom)
                transaction.closeHistoryRange(peerId: peerId, threadId: sp.threadId, namespace: namespace, space: sp.space, range: Int32(lo) ... Int32(hi))
            case let .delete(id):
                transaction.deleteMessages([MessageId(peerId: peerId, namespace: namespace, id: Int32(id))], forEachMedia: nil)
            case let .retag(id, tags, custom):
                transaction.updateMessage(MessageId(peerId: peerId, namespace: namespace, id: Int32(id)), update: { current in
                    let attributes = current.attributes.filter { !($0 is ReactionsMessageAttribute) } + HistoryIndexDifferentialTests.customTagAttributes(custom)
                    return .update(StoreMessage(updating: current, attributes: attributes, tags: MessageTags(rawValue: UInt32(tags))))
                })
            case let .deleteRange(lo, hi):
                transaction.deleteMessagesInRange(peerId: peerId, namespace: namespace, minId: Int32(lo), maxId: Int32(hi), forEachMedia: nil)
            case let .clearTo(top):
                transaction.clearHistoryToTop(peerId, namespace: namespace, top: Int32(top), forEachMedia: nil)
            case .clearChat:
                transaction.clearHistory(peerId, threadId: nil, minTimestamp: nil, maxTimestamp: nil, namespaces: .just(Set([namespace])), forEachMedia: nil)
            case let .historyStart(th, id):
                transaction.markHistoryStart(peerId: peerId, namespace: namespace, threadId: th == 0 ? nil : Int64(th), id: Int32(id))
            case let .sentInPlace(id, sequenced):
                // The send's writes (`applyUpdateMessage`): the sending copy, in the Local namespace, given the Cloud id by
                // `updateMessage`, then `storeSentMessageInPlace` unless the chat held the id (the copy merges into it).
                let cloudId = MessageId(peerId: peerId, namespace: namespace, id: Int32(id))
                let cloudIdStored = transaction.messageExists(id: cloudId)
                let message = store(id)
                self.sentCopies += 1
                let randomId = self.sentCopies
                let copy = StoreMessage(peerId: peerId, namespace: Namespaces.Message.Local, customStableId: nil, globallyUniqueId: randomId, groupingKey: nil, threadId: message.threadId, timestamp: message.timestamp, flags: [.Unsent], tags: message.tags, globalTags: [], localTags: [], forwardInfo: nil, authorId: peerId, text: message.text, attributes: message.attributes, media: [])
                guard let localId = transaction.addMessages([copy], location: .Random)[randomId] else {
                    XCTFail("no sending copy for \(id)")
                    return
                }
                transaction.updateMessage(localId, update: { _ in .update(message) })
                if !cloudIdStored {
                    transaction.storeSentMessageInPlace(cloudId, sequenced: sequenced)
                }
            case let .clearThread(th):
                transaction.clearHistory(peerId, threadId: Int64(th), minTimestamp: nil, maxTimestamp: nil, namespaces: .just(Set([namespace])), forEachMedia: nil)
            case let .setAnchor(set, anchor):
                transaction.setMessageHistoryAnchor(peerId: peerId, namespace: namespace, anchor: set ? .id(Int32(anchor)) : .none)
            case let .fillToTop(n):
                raiseHistoryAnchorOverMainHoles(transaction: transaction, peerId: peerId, to: Int32(n))
            case let .dialogAnchor(top):
                setHistoryAnchorFromDialogTop(transaction: transaction, peerId: peerId, topMessageId: Int32(top))
            case let .seed(thread, tag, custom):
                if custom != 0 {
                    let _ = transaction.getCustomTagHoles(peerId: peerId, threadId: thread == 0 ? nil : Int64(thread), namespace: namespace, tag: HistoryIndexDifferentialTests.customTag(custom - 1), regularTag: HistoryIndexDifferentialTests.messageTag(tag), in: 1 ... HistoryIndexDifferentialTests.n)
                } else {
                    let _ = transaction.getHoles(peerId: peerId, threadId: Int64(thread), namespace: namespace, space: .tag(HistoryIndexDifferentialTests.messageTag(tag)), in: 1 ... HistoryIndexDifferentialTests.n)
                }
            case let .fill(thread, tag, custom, page, gone, lo, hi, sent):
                // `historyFillStore`'s writes for a `.direct` fill: the page stored as a fill of its space, the
                // confirmation's gone deleted, the range closed but for the holes kept below a newer message, a thread's
                // fill mark raised after a fill of its own space (a channel's only: `raiseHistoryThreadFillMark` checks).
                // The view that asked the fill read its space first (a thread's tag space, a custom tag's with a tag, is
                // seeded by that read).
                let sp = HistoryIndexDifferentialTests.space(thread: thread, tag: tag, custom: custom)
                let closedRange = Int32(lo) ... Int32(hi)
                if let threadId = sp.threadId, case let .tag(spaceTag) = sp.space {
                    let _ = transaction.getHoles(peerId: peerId, threadId: threadId, namespace: namespace, space: .tag(spaceTag), in: 1 ... HistoryIndexDifferentialTests.n)
                }
                if case let .customTag(customTag, regularTag) = sp.space {
                    let _ = transaction.getCustomTagHoles(peerId: peerId, threadId: sp.threadId, namespace: namespace, tag: customTag, regularTag: regularTag, in: 1 ... HistoryIndexDifferentialTests.n)
                }
                // Reach: the space's newest stored message by date is not its newest by id (an imported one above it).
                let members = transaction.messageIdsInRange(peerId: peerId, namespace: namespace, range: 1 ... HistoryIndexDifferentialTests.n, limit: 1000).map { UInt64($0.id) }.filter { HistoryIndexDifferentialTests.inSpace(messages[Int($0) - 1], thread: thread, tag: tag, custom: custom) }
                let byDate: (Set<UInt64>) -> UInt64? = { ids in
                    ids.max(by: { (HistoryIndexDifferentialTests.date($0, dates: dates), $0) < (HistoryIndexDifferentialTests.date($1, dates: dates), $1) })
                }
                if let byId = members.max(), let newestByDate = byDate(Set(members)), byId != newestByDate {
                    self.fillsOverImported += 1
                    // The fill's floor below its page by date lower than by id, with the page above both.
                    var anchor: UInt64 = 0
                    if case let .id(a) = transaction.getMessageHistoryAnchor(peerId: peerId, namespace: namespace) {
                        anchor = UInt64(max(0, a))
                    }
                    if let highest = page.max(), let lowest = page.min() {
                        let provenFrom = highest >= lo ? lo : lowest
                        if max(anchor, newestByDate) < max(anchor, byId), max(anchor, newestByDate) + 1 < provenFrom {
                            self.fillsFloorLower += 1
                        }
                    }
                }
                let _ = transaction.addMessages(page.map(store), location: .Fill(sp.space, threadId: sp.threadId, range: closedRange))
                if !gone.isEmpty {
                    transaction.deleteMessages(gone.map { MessageId(peerId: peerId, namespace: namespace, id: Int32($0)) }, forEachMedia: nil)
                }
                let answerIds = page.map { Int32($0) }
                let membersAfter = Set(transaction.messageIdsInRange(peerId: peerId, namespace: namespace, range: 1 ... HistoryIndexDifferentialTests.n, limit: 1000).map { UInt64($0.id) }.filter { HistoryIndexDifferentialTests.inSpace(messages[Int($0) - 1], thread: thread, tag: tag, custom: custom) })
                if let byId = membersAfter.max(), let newestByDate = byDate(membersAfter), byId != newestByDate {
                    var anchor: UInt64 = 0
                    if case let .id(a) = transaction.getMessageHistoryAnchor(peerId: peerId, namespace: namespace) {
                        anchor = UInt64(max(0, a))
                    }
                    if max(anchor, newestByDate) < byId, byId > sent, byId > (page.max() ?? (lo - 1)) + 1 {
                        self.commitsProvenLower += 1
                    }
                }
                let kept = historyFillHolesKeptBelowNewerStore(transaction: transaction, peerId: peerId, threadId: sp.threadId, namespace: namespace, space: sp.space, answerIds: answerIds, closedRange: closedRange, newestAtSend: sent == 0 ? nil : Int32(sent))
                let closed = IndexSet(integersIn: Int(lo) ... Int(hi)).subtracting(kept)
                for part in closed.rangeView {
                    transaction.closeHistoryRange(peerId: peerId, threadId: sp.threadId, namespace: namespace, space: sp.space, range: Int32(part.lowerBound) ... Int32(part.upperBound - 1))
                }
                if !kept.isEmpty {
                    self.fillsKeeping += 1
                }
                if let threadId = sp.threadId, case .everywhere = sp.space {
                    let before = transaction.getMessageHistoryThreadFillMark(peerId: peerId, threadId: threadId, namespace: namespace)
                    raiseHistoryThreadFillMark(transaction: transaction, peerId: peerId, threadId: threadId, closed: closed, answerIds: answerIds)
                    if transaction.getMessageHistoryThreadFillMark(peerId: peerId, threadId: threadId, namespace: namespace) != before {
                        self.marksRaised += 1
                    }
                }
            }
        }
    }

    /// Fills that kept holes below a newer message (I-2) and fills that raised a thread's fill mark, over the run.
    private var fillsKeeping = 0
    private var marksRaised = 0
    /// Fills of a space whose newest stored message by date was not its newest by id (an imported message above it).
    private var fillsOverImported = 0
    /// Of those, fills whose floor below the page is lower by date than by id (Postbox holes more), and commits whose
    /// proven top by date is below the newest id by id where that newest is past the send's and the answer's (I-2 keeps
    /// less).
    private var fillsFloorLower = 0
    private var commitsProvenLower = 0
    /// The sending copies' random ids, one per sent message (a repeated random id would be taken for the same message).
    private var sentCopies: Int64 = 0
    /// The seed's imported ids and their dates (`randomDates`).
    private var dates: [UInt64: Int32] = [:]

    private static func ids(_ set: IndexSet) -> String {
        return "[" + set.map { "\($0)" }.joined(separator: ",") + "]"
    }

    /// `HoleRunConfig.canonical`'s text, read from Postbox (`customs`: the custom tags compared, none in a channel).
    private func canonical(peerId: PeerId, customs: [UInt64]) -> String {
        let n = HistoryIndexDifferentialTests.n
        let namespace = Namespaces.Message.Cloud
        return self.fixture.transaction { transaction -> String in
            let stored = transaction.messageIdsInRange(peerId: peerId, namespace: namespace, range: 1 ... n, limit: 1000).map { $0.id }.sorted()
            let anchor: String
            if case let .id(id)? = transaction.getMessageHistoryAnchor(peerId: peerId, namespace: namespace) {
                anchor = "\(id)"
            } else {
                anchor = "-"
            }
            let holes: (Int64?, MessageHistoryHoleSpace) -> String = { threadId, space in
                HistoryIndexDifferentialTests.ids(transaction.getHoles(peerId: peerId, threadId: threadId, namespace: namespace, space: space, in: 1 ... n))
            }
            var text = "stored=[\(stored.map { "\($0)" }.joined(separator: ","))] anchor=\(anchor) main=\(holes(nil, .everywhere))"
            for bit in HistoryIndexDifferentialTests.tagBits {
                text += " t\(bit)=\(holes(nil, .tag(HistoryIndexDifferentialTests.messageTag(bit))))"
            }
            for threadId in HistoryIndexDifferentialTests.threads {
                let mark = transaction.getMessageHistoryThreadFillMark(peerId: peerId, threadId: threadId, namespace: namespace) ?? 0
                text += " th\(threadId)=\(holes(threadId, .everywhere)) mark\(threadId)=\(mark)"
                for bit in HistoryIndexDifferentialTests.tagBits {
                    // An unseeded tag space has no rows and is one hole over every id; reading it would seed it.
                    let tag = HistoryIndexDifferentialTests.messageTag(bit)
                    let covered = transaction.isThreadTagHoleSpaceSeeded(peerId: peerId, threadId: threadId, tag: tag) ? holes(threadId, .tag(tag)) : HistoryIndexDifferentialTests.ids(IndexSet(integersIn: 1 ... Int(n)))
                    text += " th\(threadId)t\(bit)=\(covered)"
                }
            }
            // A custom tag's space never touched has no rows and is one hole over every id; reading it would seed it.
            let customHoles: (Int64?, UInt64, MessageTags?) -> String = { threadId, custom, regularTag in
                let tag = HistoryIndexDifferentialTests.customTag(custom)
                if !transaction.isCustomTagHoleSpaceInitialized(peerId: peerId, threadId: threadId, tag: tag, regularTag: regularTag) {
                    return HistoryIndexDifferentialTests.ids(IndexSet(integersIn: 1 ... Int(n)))
                }
                return HistoryIndexDifferentialTests.ids(transaction.getCustomTagHoles(peerId: peerId, threadId: threadId, namespace: namespace, tag: tag, regularTag: regularTag, in: 1 ... n))
            }
            let customSpaces: [(Int64?, String)] = [(nil, "")] + HistoryIndexDifferentialTests.threads.map { ($0, "th\($0)") }
            for custom in customs {
                for (threadId, name) in customSpaces {
                    text += " \(name)c\(custom)=\(customHoles(threadId, custom, nil))"
                    for bit in HistoryIndexDifferentialTests.tagBits {
                        text += " \(name)c\(custom)t\(bit)=\(customHoles(threadId, custom, HistoryIndexDifferentialTests.messageTag(bit)))"
                    }
                }
            }
            return text
        } ?? "no transaction"
    }

    /// The target's fixture opens Postbox with the target's rules (`POSTBOX_INDEX_RULES`): unset (`TelegramCoreTests`), the
    /// app's default, the proved Lean index's; `swift` on `TelegramCoreTestsSwiftIndex`; `checked` on the two Lean targets.
    func testTheFixtureOpensPostboxWithTheTargetsRules() {
        let expected: PostboxIndexRules
        switch ProcessInfo.processInfo.environment["POSTBOX_INDEX_RULES"] {
        case "swift":
            expected = .swift
        case "checked":
            expected = .checked
        default:
            expected = .lean
        }
        XCTAssertEqual(self.fixture.postbox.indexRules, expected)
    }

    func testHoleOperationsMatchTheModel() throws {
        var counts: [String: Int] = [:]
        var runs = 0
        defer {
            print("HistoryIndexDifferentialTests: \(runs) runs; ops \(counts.sorted { $0.key < $1.key }.map { "\($0.key) \($0.value)" }.joined(separator: ", ")); fills keeping holes \(self.fillsKeeping), thread marks raised \(self.marksRaised), fills over imported history \(self.fillsOverImported) (floor lower \(self.fillsFloorLower), I-2 commits lower \(self.commitsProvenLower)); drawn \(HistoryIndexDifferentialTests.drawn.sorted { "\($0.key)" < "\($1.key)" }.map { "\($0.key) \($0.value)" }.joined(separator: ", "))")
            XCTAssertGreaterThan(self.fillsFloorLower, 0, "no fill's floor below its page was lower by date than by id")
            XCTAssertGreaterThan(self.commitsProvenLower, 0, "no fill's commit had its space's newest by date below its newest by id")
            for kind in HistoryIndexDifferentialTests.enabledOps {
                XCTAssertGreaterThan(HistoryIndexDifferentialTests.drawn[kind] ?? 0, 0, "\(kind) is on but was never drawn")
            }
        }
        for rules in [StateSyncFixture.indexRules == .checked ? PostboxIndexRules.checked : .swift, .lean] {
            if let fixture = self.fixture {
                XCTAssertTrue(fixture.close(), "the Postbox was still retained at close")
            }
            self.fixture = try StateSyncFixture(name: "history-index-\(rules)", indexRules: rules)
            XCTAssertEqual(self.fixture.postbox.indexRules, rules)
            try self.runSeeds(rules: rules, counts: &counts, runs: &runs)
        }
    }

    /// The Postbox reopens of `testRuleSetsAlternateOverOneDatabase`, and its ops under each rule set.
    private var reopens = 0
    private var opsUnder: [PostboxIndexRules: Int] = [:]

    /// Review Focus 4 of the C4a.2 plan: the app and the notification extension open one database under different rules,
    /// each latched at its own launch (P9). Test 5's 200 seeds, the rules chosen per op at random and the Postbox reopened
    /// over the same database whenever they change: after every op the canonical text is the Lean store's, as with one
    /// rule set alone.
    func testRuleSetsAlternateOverOneDatabase() throws {
        var counts: [String: Int] = [:]
        var runs = 0
        let swiftRules: PostboxIndexRules = StateSyncFixture.indexRules == .checked ? .checked : .swift
        let start = CFAbsoluteTimeGetCurrent()
        try self.runSeeds(rules: swiftRules, counts: &counts, runs: &runs, alternating: true)
        print("HistoryIndexDifferentialTests (alternating): \(runs) runs, \(self.reopens) reopens, ops under \(swiftRules) \(self.opsUnder[swiftRules] ?? 0), under lean \(self.opsUnder[.lean] ?? 0), \(Int(CFAbsoluteTimeGetCurrent() - start)) s")
        XCTAssertGreaterThan(self.reopens, 0)
        XCTAssertGreaterThan(self.opsUnder[swiftRules] ?? 0, 0)
        XCTAssertGreaterThan(self.opsUnder[.lean] ?? 0, 0)
    }

    /// `alternating`: each op runs under `rules` or the Lean index's, chosen at random (`testRuleSetsAlternateOverOneDatabase`).
    private func runSeeds(rules: PostboxIndexRules, counts: inout [String: Int], runs: inout Int, alternating: Bool = false) throws {
        for seed in UInt64(1) ... 200 {
            runs += 1
            var rng = Rng(state: seed)
            // The rules' choice, apart from the ops' draws, so the ops are test 5's.
            var choice = Rng(state: seed &* 0x2545F4914F6CDD1D)
            let channel = seed % 2 == 0
            let peerId = channel ? StateSyncFixture.channelPeerId(Int64(30_000 + seed)) : StateSyncFixture.userPeerId(Int64(30_000 + seed))
            let messages = HistoryIndexDifferentialTests.randomMessages(&rng, channel: channel)
            let customs = channel ? [] : HistoryIndexDifferentialTests.customs
            var used = Set<UInt64>()
            var stored = Set<UInt64>()
            var drawing = messages
            let ops = (0 ..< 60).map { _ in HistoryIndexDifferentialTests.randomOp(&rng, messages: &drawing, channel: channel, used: &used, stored: &stored) }
            let cfg = SyncModelHoleRunConfig(channel: channel, threads: HistoryIndexDifferentialTests.threads.map { UInt64($0) }, customs: customs, msgs: messages)
            let expected = syncModelHoleStoreRun(cfg: cfg, ops: ops, n: UInt64(HistoryIndexDifferentialTests.n))
            XCTAssertEqual(expected.count, ops.count)
            self.dates = HistoryIndexDifferentialTests.randomDates(seed: seed)
            self.setUp(peerId: peerId)
            // Each id's spaces as the ops so far left them (a retag changes them).
            var current = messages
            for step in 0 ..< ops.count {
                counts["\(ops[step])".prefix(while: { $0 != "(" }).components(separatedBy: ".").last ?? "?", default: 0] += 1
                var opRules = rules
                if alternating {
                    opRules = choice.below(2) == 0 ? rules : .lean
                    if self.fixture.postbox.indexRules != opRules {
                        let released = try self.fixture.reopen(indexRules: opRules)
                        XCTAssertTrue(released, "the Postbox was still retained at reopen")
                        self.reopens += 1
                    }
                    guard self.fixture.postbox.indexRules == opRules else {
                        XCTFail("seed \(seed) op \(step): the Postbox runs \(self.fixture.postbox.indexRules), not \(opRules)")
                        return
                    }
                    self.opsUnder[opRules, default: 0] += 1
                }
                self.apply(ops[step], peerId: peerId, messages: current)
                if case let .retag(id, tags, custom) = ops[step] {
                    current[Int(id) - 1] = SyncModelHoleMsg(id: id, thread: current[Int(id) - 1].thread, tags: tags, custom: custom)
                }
                let postbox = self.canonical(peerId: peerId, customs: customs)
                if postbox != expected[step] {
                    XCTFail("\(alternating ? "alternating, op under \(opRules)" : "\(rules)") rules, seed \(seed) (\(channel ? "channel" : "user")), op \(step) \(ops[step]):\n Postbox \(postbox)\n Lean    \(expected[step])\n ops \(ops.prefix(step + 1))\n spaces \(messages.filter { $0.thread != 0 || $0.tags != 0 || !$0.custom.isEmpty }.map { "\($0.id):\($0.thread)t\($0.tags)c\($0.custom)" })\n imported \(self.dates.keys.sorted())")
                    break
                }
            }
        }
    }
}
