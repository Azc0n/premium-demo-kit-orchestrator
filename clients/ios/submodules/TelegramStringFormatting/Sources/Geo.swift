import Foundation
import MapKit
import TelegramPresentationData
import TelegramCore

/// The distance formatters' locale: the strings' language with the system region, or the offline promo demo's
/// `TelegramOfflineDemo.distanceLocaleIdentifier` (units and spelling independent of the simulator's region).
private func distanceLocale(strings: PresentationStrings) -> Locale {
    if TelegramOfflineDemo.isEnabled, let identifier = TelegramOfflineDemo.distanceLocaleIdentifier {
        return Locale(identifier: identifier)
    }
    return localeWithStrings(strings)
}

private var sharedShortDistanceFormatter: MKDistanceFormatter?
public func shortStringForDistance(strings: PresentationStrings, distance: Int32) -> String {
    let distanceFormatter: MKDistanceFormatter
    if let currentDistanceFormatter = sharedShortDistanceFormatter {
        distanceFormatter = currentDistanceFormatter
    } else {
        distanceFormatter = MKDistanceFormatter()
        distanceFormatter.unitStyle = .abbreviated
        sharedShortDistanceFormatter = distanceFormatter
    }
    
    let locale = distanceLocale(strings: strings)
    if distanceFormatter.locale != locale {
        distanceFormatter.locale = locale
    }
    
    let distance = max(1, distance)
    var result = distanceFormatter.string(fromDistance: Double(distance))
    if result.hasPrefix("0 ") {
        result = result.replacingOccurrences(of: "0 ", with: "1 ")
    }
    return result
}

private var sharedDistanceFormatter: MKDistanceFormatter?
public func stringForDistance(strings: PresentationStrings, distance: CLLocationDistance) -> String {
    let distanceFormatter: MKDistanceFormatter
    if let currentDistanceFormatter = sharedDistanceFormatter {
        distanceFormatter = currentDistanceFormatter
    } else {
        distanceFormatter = MKDistanceFormatter()
        distanceFormatter.unitStyle = .full
        sharedDistanceFormatter = distanceFormatter
    }
    
    let locale = distanceLocale(strings: strings)
    if distanceFormatter.locale != locale {
        distanceFormatter.locale = locale
    }
    
    return distanceFormatter.string(fromDistance: distance)
}

public func flagEmoji(countryCode: String) -> String {
    if countryCode.uppercased() == "FT" {
        return "🏴‍☠️"
    }
    let base : UInt32 = 127397
    var flagString = ""
    for v in countryCode.uppercased().unicodeScalars {
        flagString.unicodeScalars.append(UnicodeScalar(base + v.value)!)
    }
    return flagString
}
