import Foundation
import Postbox
import SwiftSignalKit

/// faster_download (pipeline/clips/faster_download): scripted downloads offline. A seeded file with a profile
/// `media.download.curve` ([[seconds since the tap, fraction 0…1], …]) keeps its complete local data (the player reads
/// it), but its message status reads `.Remote` until the tap, then `.Fetching` along the curve on the clip clock, then
/// `.Local` — the file and video bubbles show the download button, the "X / Y" counter and the finished state as for a
/// real download. A video plays inline only once its download started (`isStarted`, the media node's autoplay gate).
public final class OfflineDemoScriptedDownload {
    public let curve: [(Double, Double)]
    public let declaredSize: Int64
    let status = ValuePromise<MediaResourceStatus>(.Remote(progress: 0.0), ignoreRepeated: true)
    public fileprivate(set) var isStarted = false
    fileprivate var timer: SwiftSignalKit.Timer?
    fileprivate var startTime: Double = 0.0

    init(curve: [(Double, Double)], declaredSize: Int64) {
        self.curve = curve.isEmpty ? [(0.0, 0.0), (1.0, 1.0)] : curve
        self.declaredSize = declaredSize
    }

    func fraction(at t: Double) -> Double {
        guard let first = self.curve.first, t > first.0 else {
            return self.curve.first?.1 ?? 0.0
        }
        for i in 1 ..< self.curve.count {
            let (b, fb) = self.curve[i]
            if t <= b {
                let (a, fa) = self.curve[i - 1]
                let u = b > a ? (t - a) / (b - a) : 1.0
                return fa + (fb - fa) * u
            }
        }
        return self.curve.last?.1 ?? 1.0
    }
}

public extension TelegramOfflineDemo {
    /// faster_download: the scripted downloads by resource id (registered while the profile's messages are seeded).
    static var scriptedDownloads: [MediaResourceId: OfflineDemoScriptedDownload] = [:]

    static func registerScriptedDownload(resourceId: MediaResourceId, curve: [(Double, Double)], declaredSize: Int64) {
        scriptedDownloads[resourceId] = OfflineDemoScriptedDownload(curve: curve, declaredSize: declaredSize)
    }

    /// The scripted status of a seeded file, nil when its download is not scripted.
    static func scriptedDownloadStatus(resourceId: MediaResourceId) -> Signal<MediaResourceStatus, NoError>? {
        guard isEnabled, let download = scriptedDownloads[resourceId] else {
            return nil
        }
        return download.status.get()
    }

    /// The fetch of a file with a scripted download: starts its clock (once) and calls `started` on the main queue;
    /// false when the download is not scripted.
    static func startScriptedDownload(resourceId: MediaResourceId, started: @escaping () -> Void) -> Bool {
        guard isEnabled, let download = scriptedDownloads[resourceId] else {
            return false
        }
        Queue.mainQueue().async {
            if download.isStarted {
                return
            }
            download.isStarted = true
            download.startTime = CFAbsoluteTimeGetCurrent()
            let end = download.curve.last?.0 ?? 1.0
            download.status.set(.Fetching(isActive: true, progress: Float(download.fraction(at: 0.0))))
            let timer = SwiftSignalKit.Timer(timeout: 1.0 / 30.0, repeat: true, completion: { [download] in
                let t = CFAbsoluteTimeGetCurrent() - download.startTime
                if t >= end {
                    download.timer?.invalidate()
                    download.timer = nil
                    download.status.set(.Local)
                } else {
                    download.status.set(.Fetching(isActive: true, progress: Float(download.fraction(at: t))))
                }
            }, queue: Queue.mainQueue())
            download.timer = timer
            timer.start()
            started()
        }
        return true
    }

    /// more_upload's rewind: the download's clock back to `at` seconds since its start (running again if it had
    /// finished); false when the download is not scripted.
    @discardableResult
    static func restartScriptedDownload(resourceId: MediaResourceId, at: Double) -> Bool {
        guard isEnabled, let download = scriptedDownloads[resourceId] else {
            return false
        }
        Queue.mainQueue().async {
            download.isStarted = true
            download.startTime = CFAbsoluteTimeGetCurrent() - at
            download.status.set(.Fetching(isActive: true, progress: Float(download.fraction(at: at))))
            if download.timer == nil {
                let end = download.curve.last?.0 ?? 1.0
                let timer = SwiftSignalKit.Timer(timeout: 1.0 / 30.0, repeat: true, completion: { [download] in
                    let t = CFAbsoluteTimeGetCurrent() - download.startTime
                    if t >= end {
                        download.timer?.invalidate()
                        download.timer = nil
                        download.status.set(.Local)
                    } else {
                        download.status.set(.Fetching(isActive: true, progress: Float(download.fraction(at: t))))
                    }
                }, queue: Queue.mainQueue())
                download.timer = timer
                timer.start()
            }
        }
        return true
    }

    /// The warm-up's reset: every scripted file back to "not downloaded".
    static func resetScriptedDownloads() {
        Queue.mainQueue().async {
            for (_, download) in scriptedDownloads {
                download.timer?.invalidate()
                download.timer = nil
                download.isStarted = false
                download.status.set(.Remote(progress: 0.0))
            }
        }
    }
}

/// faster_download: re-stores a message unchanged, so the chat lays its item out again (a video's autoplay gate opened
/// by its scripted download).
public func offlineDemoTouchMessage(account: Account, id: MessageId) {
    let _ = account.postbox.transaction({ transaction -> Void in
        transaction.updateMessage(id, update: { current in
            var storeForwardInfo: StoreMessageForwardInfo?
            if let forwardInfo = current.forwardInfo {
                storeForwardInfo = StoreMessageForwardInfo(forwardInfo)
            }
            return .update(StoreMessage(id: current.id, customStableId: nil, globallyUniqueId: current.globallyUniqueId, groupingKey: current.groupingKey, threadId: current.threadId, timestamp: current.timestamp, flags: StoreMessageFlags(current.flags), tags: current.tags, globalTags: current.globalTags, localTags: current.localTags, forwardInfo: storeForwardInfo, authorId: current.author?.id, text: current.text, attributes: current.attributes, media: current.media))
        })
    }).startStandalone()
}
