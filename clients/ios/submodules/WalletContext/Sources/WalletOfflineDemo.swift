import Foundation
import SwiftSignalKit
import TelegramCore
import WalletEngineFFI

/// Offline demo mode (`--wallet-demo`, see docs/promo-demos.md): the wallet publishes a local state
/// — a fixed balance and the account's seeded collectible gifts — and never touches the network,
/// the keychain or the blockchain. Card sticker edits stay local. Nothing here runs in a normal launch.
@available(macOS 10.15, *)
enum WalletOfflineDemo {
    static var isEnabled: Bool { TelegramOfflineDemo.isEnabled }

    static func address(seed: UInt64) -> String {
        var hash = ""
        var value = seed &* 0x9e37_79b9_7f4a_7c15
        for _ in 0 ..< 4 {
            value = value &* 6_364_136_223_846_793_005 &+ 1_442_695_040_888_963_407
            hash += String(format: "%016llx", value)
        }
        let raw = "0:" + hash
        return (try? convertTonAddress(value: raw, format: .userFriendly(bounceable: false, testnet: false))) ?? raw
    }

    static let walletAddress = address(seed: 0x5157_4a11_57a1)
}

@available(macOS 10.15, *)
extension WalletContextImpl {
    func applyOfflineDemoState(gifts: [StarGift.UniqueGift]) {
        guard !self.isShutdown else { return }
        self.isStoredStateRestored = true
        let info = WalletContext.WalletInfo(
            address: WalletOfflineDemo.walletAddress,
            publicKey: String(repeating: "7a", count: 32),
            backupEnabled: true,
            canExportPhrase: true,
            canEnableBackup: false,
            canSign: true
        )
        let items = gifts.enumerated().map { index, gift in
            WalletContext.Collectible(nft: WalletNftItem(
                collectionAddress: WalletOfflineDemo.address(seed: 0xc011_ec70 &+ UInt64(index)),
                address: WalletOfflineDemo.address(seed: 0x6100_0000 &+ UInt64(index)),
                ownerAddress: info.address,
                index: "\(gift.number)",
                name: "\(gift.title) #\(gift.number)",
                description: nil,
                image: nil,
                imageSmall: nil,
                contentUrl: nil,
                lottie: nil,
                attributes: nil,
                extra: nil,
                gift: gift
            ))
        }
        let now = Int32(Date().timeIntervalSince1970)
        self.replaceState(
            phase: .wallet(info),
            balance: .value(TelegramOfflineDemo.walletBalance, updatedAt: now),
            transactions: WalletContext.TransactionsState(items: [], offset: 0, canLoadMore: false, isLoadingMore: false, error: nil),
            collectibles: WalletContext.CollectiblesState(items: items, nextOffset: nil, isLoadingMore: false, error: nil),
            pendingTransfers: [],
            activeOperation: nil,
            fiat: WalletContext.FiatState(
                selectedCurrency: .usd,
                rates: .value([.usd: WalletContext.FiatRate(unitsPerUsd: 1.0, unitsPerGram: 5.69)], updatedAt: now)
            )
        )
    }
}
