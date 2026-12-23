import Foundation

// Typed content written by tools/build_native_content.py (Resources/native/sNN.json).
// Content edits happen in the Master Guide; nothing here should need to change
// unless the schema version does.

struct NativeSection: Decodable {
    let schema: Int
    let id: String
    let num: String
    let title: String
    let desc: String
    let blocks: [Block]
}

/// One run of inline text: plain/bold/italic/sub/superscript text, or a citation.
struct InlineRun: Decodable, Hashable {
    let t: String
    let s: String
    let b: Bool?
    let i: Bool?
    let sub: Bool?
    let sup: Bool?
    let refs: [Int]?

    var isCitation: Bool { t == "cite" }
    var bold: Bool { b ?? false }
    var italic: Bool { i ?? false }
    var subscripted: Bool { sub ?? false }
    var superscripted: Bool { sup ?? false }
}

typealias Inlines = [InlineRun]

extension Array where Element == InlineRun {
    var plainText: String { map(\.s).joined() }
}

struct TableCell: Decodable, Hashable {
    let inlines: Inlines
    let hl: Bool?
    var highlighted: Bool { hl ?? false }
}

struct AlgorithmStep: Decodable, Hashable {
    let n: String
    let inlines: Inlines
    let outcomes: [Inlines]
}

struct StatItem: Decodable, Hashable {
    let value: Inlines
    let label: Inlines
}

struct ImageBlock: Decodable, Hashable {
    let asset: String
    let alt: String
    let caption: Inlines
    let width: Int
    let height: Int
    let maxWidth: Int?
    /// Transparent layer with the labels and arrows, same size as the image.
    let labels: String?

    var aspectRatio: CGFloat { height > 0 ? CGFloat(width) / CGFloat(height) : 4.0 / 3.0 }
}

/// Card, view and heading accent: a (gold), b (blue), g (green), p (purple), r (red), o (orange).
typealias Tone = String

indirect enum Block: Decodable, Hashable {
    case heading(level: Int, inlines: Inlines, anchor: String?, tone: Tone?)
    case paragraph(inlines: Inlines, style: String?)
    case list(ordered: Bool, items: [Inlines])
    case table(header: [TableCell], rows: [[TableCell]])
    case card(tone: Tone?, title: Inlines, blocks: [Block])
    case callout(kind: String, label: String, blocks: [Block])
    case algorithm(steps: [AlgorithmStep])
    case finding(name: Inlines, detail: Inlines)
    case stats(items: [StatItem])
    case view(tone: Tone, name: Inlines, detail: Inlines)
    case image(ImageBlock)
    /// The eFAST sweep viewer (native/sweeps.json).
    case sweeps
    case grid(columns: Int, items: [Block])
    case reference(n: Int, inlines: Inlines)
    case divider
    /// A block type this build of the app doesn't know (newer content). Rendered as nothing.
    case unknown(String)

    private enum Key: String, CodingKey {
        case type, level, inlines, anchor, tone, style, ordered, items, header, rows
        case title, blocks, kind, label, steps, name, detail, columns, n
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Key.self)
        let type = try c.decode(String.self, forKey: .type)
        switch type {
        case "heading":
            self = .heading(level: try c.decode(Int.self, forKey: .level),
                            inlines: try c.decode(Inlines.self, forKey: .inlines),
                            anchor: try c.decodeIfPresent(String.self, forKey: .anchor),
                            tone: try c.decodeIfPresent(String.self, forKey: .tone))
        case "paragraph":
            self = .paragraph(inlines: try c.decode(Inlines.self, forKey: .inlines),
                              style: try c.decodeIfPresent(String.self, forKey: .style))
        case "list":
            self = .list(ordered: try c.decode(Bool.self, forKey: .ordered),
                         items: try c.decode([Inlines].self, forKey: .items))
        case "table":
            self = .table(header: try c.decode([TableCell].self, forKey: .header),
                          rows: try c.decode([[TableCell]].self, forKey: .rows))
        case "card":
            self = .card(tone: try c.decodeIfPresent(String.self, forKey: .tone),
                         title: try c.decode(Inlines.self, forKey: .title),
                         blocks: try c.decode([Block].self, forKey: .blocks))
        case "callout":
            self = .callout(kind: try c.decode(String.self, forKey: .kind),
                            label: try c.decode(String.self, forKey: .label),
                            blocks: try c.decode([Block].self, forKey: .blocks))
        case "algorithm":
            self = .algorithm(steps: try c.decode([AlgorithmStep].self, forKey: .steps))
        case "finding":
            self = .finding(name: try c.decode(Inlines.self, forKey: .name),
                            detail: try c.decode(Inlines.self, forKey: .detail))
        case "stats":
            self = .stats(items: try c.decode([StatItem].self, forKey: .items))
        case "view":
            self = .view(tone: try c.decode(String.self, forKey: .tone),
                         name: try c.decode(Inlines.self, forKey: .name),
                         detail: try c.decode(Inlines.self, forKey: .detail))
        case "image":
            self = .image(try ImageBlock(from: decoder))
        case "sweeps":
            self = .sweeps
        case "grid":
            self = .grid(columns: try c.decode(Int.self, forKey: .columns),
                         items: try c.decode([Block].self, forKey: .items))
        case "reference":
            self = .reference(n: try c.decode(Int.self, forKey: .n),
                              inlines: try c.decode(Inlines.self, forKey: .inlines))
        case "divider":
            self = .divider
        default:
            self = .unknown(type)
        }
    }
}

/// A top-level block with a stable identity, so ScrollViewReader can jump to
/// subsection headings inside a LazyVStack.
struct IdentifiedBlock: Identifiable {
    let id: String
    let block: Block

    static func list(_ blocks: [Block]) -> [IdentifiedBlock] {
        blocks.enumerated().map { index, block in
            if case let .heading(_, _, anchor?, _) = block {
                return IdentifiedBlock(id: anchor, block: block)
            }
            if case let .reference(n, _) = block {
                return IdentifiedBlock(id: "ref-\(n)", block: block)
            }
            return IdentifiedBlock(id: "block-\(index)", block: block)
        }
    }
}

struct SearchEntry: Decodable, Hashable {
    let section: String
    let subsection: String?
    let heading: String?
    let text: String
}
