import SwiftUI

enum Theme {
    static let navyBg = Color(hex: "#0d1b2e")
    static let navyDark = Color(hex: "#0a1525")
    static let navyPanel = Color(hex: "#0f2035")
    static let gold = Color(hex: "#c9a84c")
    static let text = Color(hex: "#d4dbe8")
    static let textDim = Color(hex: "#7a98b8")
    static let textMuted = Color(hex: "#4a6a8a")
    static let border = Color(hex: "#1e3354")

    static let em = Color(hex: "#5bafd6")
    static let emBg = Color(hex: "#1a3a5c")
    static let cc = Color(hex: "#9b77d4")
    static let ccBg = Color(hex: "#2a1a3c")
    static let anes = Color(hex: "#6abf6a")
    static let anesBg = Color(hex: "#1a2e1a")
    static let trauma = Color(hex: "#d46a6a")
    static let traumaBg = Color(hex: "#3c1a1a")
    static let ob = Color(hex: "#d4a06a")
    static let obBg = Color(hex: "#3c2a1a")

    // Section content (native block views). Values mirror the guide's guide.css
    // so native sections match the PWA side by side.
    static let bodyText = Color(hex: "#b0c4dc")
    static let cardText = Color(hex: "#8aaabf")
    static let algoText = Color(hex: "#a0c0e0")
    static let panelDeep = Color(hex: "#081520")
    static let statBg = Color(hex: "#0a1a2e")
    static let tableHead = Color(hex: "#1a3050")
    static let lineStrong = Color(hex: "#2a4a6e")
    static let lineSoft = Color(hex: "#1a2d45")
    static let subtitleBlueLine = Color(hex: "#1a3a5c")

    /// Accent for a card, view or heading tone: a (gold), b (blue), g (green), p (purple), r (red), o (orange).
    static func tone(_ tone: String?) -> Color {
        switch tone {
        case "b": return em
        case "g": return anes
        case "p": return cc
        case "r": return trauma
        case "o": return ob
        default: return gold
        }
    }

    /// Callout accent and background tint, by kind (pearl, warn, crit, tip, peds, ok).
    static func callout(_ kind: String) -> (accent: Color, fill: Color) {
        switch kind {
        case "warn": return (trauma, trauma.opacity(0.08))
        case "crit": return (trauma, trauma.opacity(0.14))
        case "tip": return (em, em.opacity(0.08))
        case "ok": return (anes, anes.opacity(0.08))
        case "peds": return (ob, ob.opacity(0.10))
        default: return (gold, gold.opacity(0.08))
        }
    }

    static func calloutIcon(_ kind: String) -> String {
        switch kind {
        case "warn": return "exclamationmark.triangle.fill"
        case "crit": return "exclamationmark.octagon.fill"
        case "tip": return "info.circle.fill"
        case "ok": return "checkmark.circle.fill"
        case "peds": return "figure.and.child.holdinghands"
        default: return "lightbulb.fill"
        }
    }
}

extension Color {
    init(hex: String) {
        var s = hex.trimmingCharacters(in: .whitespacesAndNewlines)
        s = s.replacingOccurrences(of: "#", with: "")
        var rgb: UInt64 = 0
        Scanner(string: s).scanHexInt64(&rgb)
        let r = Double((rgb & 0xFF0000) >> 16) / 255
        let g = Double((rgb & 0x00FF00) >> 8) / 255
        let b = Double(rgb & 0x0000FF) / 255
        self.init(red: r, green: g, blue: b)
    }
}
