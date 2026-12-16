import Foundation

/// What opening For you does (News appears, the app comes to the foreground with News on screen, the For you tab is
/// selected): on the first open after launch, and on an open at least `interval` after the feed's last refresh, a new
/// batch is fetched. Where it lands is `newsForYouOpenBatchSlidesIn`'s: at the top, slid in as a pull's, or above what
/// is on screen, which stays put, under the New posts pill (`NewsForYouNewPosts`), as Added's newer posts.
public enum NewsForYouOpenRefresh: Equatable {
    /// The cached feed is not read yet: decide again with the next state.
    case wait
    /// The feed has no posts: its own first load is under way, which a refresh would race. It is this open's refresh,
    /// and counts as the feed's last.
    case firstLoad
    /// Nothing to do: the feed's one refresh is taken, or its last was less than `interval` ago.
    case skip
    case refresh

    /// Ten minutes. Unlike Added's revalidation a refresh is not idempotent: every one takes a batch the server never
    /// hands out again, puts it above the rows, and pushes as much off the bottom of the stored top 300.
    public static let interval: Double = 10.0 * 60.0
}

/// `lastRefreshTime`: when the feed's head was last refreshed (an open's, a pull's or a reload's refresh, or its first
/// load), nil before any this launch; wall-clock seconds, so time the device spends asleep counts. A clock set back
/// past it counts as elapsed. `isRefreshOwned`: a pull or an earlier open's refresh is in flight, or a pull's posts are
/// held until its drop lands.
public func newsForYouOpenRefresh(didLoadSnapshot: Bool, hasPosts: Bool, isRefreshing: Bool, isRefreshOwned: Bool, isReloading: Bool, lastRefreshTime: Double?, now: Double) -> NewsForYouOpenRefresh {
    guard didLoadSnapshot else {
        return .wait
    }
    guard hasPosts else {
        return .firstLoad
    }
    if isRefreshing || isRefreshOwned || isReloading {
        return .skip
    }
    if let lastRefreshTime, now >= lastRefreshTime, now - lastRefreshTime < NewsForYouOpenRefresh.interval {
        return .skip
    }
    return .refresh
}

/// Whether an open's batch goes in as a pull's does (the user, 2026-12-03): at the top, the rows below sliding down and
/// the new posts lensing in marked fresh. Only on a feed the user looks at and has not started reading: For you shown
/// (the screen visible, its page selected, no search over it), resting at its very top, nothing moving it (no finger, no
/// fling) and no pull of its own under way. Otherwise the batch goes in above what is on screen, which stays put, under
/// the New posts pill: nothing moves under someone reading, and a feed off screen keeps its place.
public func newsForYouOpenBatchSlidesIn(isFeedShown: Bool, restsAtTop: Bool, isMoving: Bool, isPullIdle: Bool) -> Bool {
    return isFeedShown && restsAtTop && !isMoving && isPullIdle
}
