import SwiftUI

// Native renderer for the typed section blocks (Models/NativeContent.swift).
// One view per block type; sizes use text styles so they follow Dynamic Type,
// colours come from Theme so they match the guide's CSS.

/// Where a block sits, which decides its text size and colour (as the CSS does
/// for `p` vs `.card p`).
enum BlockContext {
    case body, card, callout

    var font: Font { self == .card ? .footnote : .subheadline }
    var color: Color { self == .card ? Theme.cardText : Theme.bodyText }
}

// MARK: - Inline text

enum InlineText {
    /// URL scheme for citation taps; SectionDetailView handles it via openURL.
    static let citationScheme = "pocusref"

    static func attributed(_ runs: Inlines, strongColor: Color? = nil) -> AttributedString {
        var out = AttributedString()
        for run in runs {
            var piece = AttributedString(run.s)
            if run.isCitation {
                piece.swiftUI.font = Font.caption2.weight(.semibold)
                piece.swiftUI.baselineOffset = 6
                let refs = (run.refs ?? []).map(String.init).joined(separator: ",")
                piece.link = URL(string: "\(citationScheme)://cite/\(refs)")
                out += piece
                continue
            }
            var intent: InlinePresentationIntent = []
            if run.bold { intent.insert(.stronglyEmphasized) }
            if run.italic { intent.insert(.emphasized) }
            if !intent.isEmpty { piece.inlinePresentationIntent = intent }
            if run.bold, let strongColor { piece.swiftUI.foregroundColor = strongColor }
            if run.superscripted || run.subscripted {
                piece.swiftUI.font = Font.caption2
                piece.swiftUI.baselineOffset = run.superscripted ? 6 : -3
            }
            out += piece
        }
        return out
    }
}

struct RichText: View {
    let runs: Inlines
    var font: Font = .subheadline
    var color: Color = Theme.bodyText
    var strongColor: Color? = nil

    var body: some View {
        Text(InlineText.attributed(runs, strongColor: strongColor))
            .font(font)
            .foregroundColor(color)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// MARK: - Dispatcher

struct BlockView: View {
    let block: Block
    var context: BlockContext = .body

    var body: some View {
        switch block {
        case let .heading(level, inlines, _, tone):
            HeadingBlockView(level: level, inlines: inlines, tone: tone)
        case let .paragraph(inlines, style):
            if style == "note" {
                RichText(runs: inlines, font: .caption, color: Theme.textMuted)
            } else {
                RichText(runs: inlines, font: context.font, color: context.color)
            }
        case let .list(ordered, items):
            ListBlockView(ordered: ordered, items: items, context: context)
        case let .table(header, rows):
            TableBlockView(header: header, rows: rows)
        case let .card(tone, title, blocks):
            CardBlockView(tone: tone, title: title, blocks: blocks)
        case let .callout(kind, label, blocks):
            CalloutBlockView(kind: kind, label: label, blocks: blocks)
        case let .algorithm(steps):
            AlgorithmBlockView(steps: steps)
        case let .finding(name, detail):
            FindingBlockView(name: name, detail: detail)
        case let .stats(items):
            StatsBlockView(items: items)
        case let .view(tone, name, detail):
            ProbeViewBlockView(tone: tone, name: name, detail: detail)
        case let .image(image):
            ImageBlockView(image: image)
        case .sweeps:
            SweepViewer()
        case let .grid(columns, items):
            GridBlockView(columns: columns, items: items, context: context)
        case let .reference(n, inlines):
            ReferenceBlockView(n: n, inlines: inlines)
        case .divider:
            Rectangle().fill(Theme.border).frame(height: 1).padding(.vertical, 6)
        case .unknown:
            EmptyView()
        }
    }
}

/// A stack of nested blocks (card and callout bodies).
struct BlockStack: View {
    let blocks: [Block]
    var context: BlockContext = .body
    var spacing: CGFloat = 8

    var body: some View {
        VStack(alignment: .leading, spacing: spacing) {
            ForEach(Array(blocks.enumerated()), id: \.offset) { _, block in
                BlockView(block: block, context: context)
            }
        }
    }
}

// MARK: - Block views

struct HeadingBlockView: View {
    let level: Int
    let inlines: Inlines
    let tone: Tone?

    var body: some View {
        if level <= 2 {
            VStack(alignment: .leading, spacing: 6) {
                Text(inlines.plainText)
                    .font(.headline.weight(.bold))
                    .foregroundColor(tone == "b" ? Theme.em : Theme.gold)
                    .fixedSize(horizontal: false, vertical: true)
                Rectangle()
                    .fill(tone == "b" ? Theme.subtitleBlueLine : Theme.border)
                    .frame(height: 1)
            }
            .padding(.top, 18)
            .accessibilityAddTraits(.isHeader)
        } else {
            Text(inlines.plainText.uppercased())
                .font(.footnote.weight(.bold))
                .tracking(0.9)
                .foregroundColor(Theme.textDim)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.top, 10)
                .accessibilityAddTraits(.isHeader)
        }
    }
}

struct ListBlockView: View {
    let ordered: Bool
    let items: [Inlines]
    let context: BlockContext

    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            ForEach(Array(items.enumerated()), id: \.offset) { index, item in
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Text(ordered ? "\(index + 1)." : "•")
                        .font(context.font)
                        .foregroundColor(context.color)
                        .accessibilityHidden(true)
                    RichText(runs: item, font: context.font, color: context.color, strongColor: Theme.text)
                }
            }
        }
        .padding(.leading, 4)
    }
}

struct TableBlockView: View {
    let header: [TableCell]
    let rows: [[TableCell]]

    @State private var availableWidth: CGFloat = 340

    private var columnCount: Int { max(header.count, rows.map(\.count).max() ?? 1) }

    /// Columns share the width when they fit; below ~130pt each, the table
    /// keeps that width and scrolls sideways, like the PWA's .table-wrap.
    private var columnWidth: CGFloat { max(130, availableWidth / CGFloat(max(columnCount, 1))) }

    var body: some View {
        ScrollView(.horizontal, showsIndicators: columnWidth * CGFloat(columnCount) > availableWidth + 1) {
            Grid(alignment: .topLeading, horizontalSpacing: 0, verticalSpacing: 0) {
                if !header.isEmpty {
                    GridRow {
                        ForEach(Array(header.enumerated()), id: \.offset) { _, cell in
                            Text(cell.inlines.plainText.uppercased())
                                .font(.caption.weight(.bold))
                                .tracking(0.7)
                                .foregroundColor(Theme.gold)
                                .fixedSize(horizontal: false, vertical: true)
                                .padding(.horizontal, 10)
                                .padding(.vertical, 9)
                                .frame(width: columnWidth, alignment: .leading)
                                .frame(maxHeight: .infinity, alignment: .topLeading)
                                .background(Theme.tableHead)
                        }
                    }
                    Rectangle().fill(Theme.gold).frame(height: 2)
                        .gridCellUnsizedAxes(.horizontal)
                }
                ForEach(Array(rows.enumerated()), id: \.offset) { rowIndex, row in
                    GridRow {
                        ForEach(Array(row.enumerated()), id: \.offset) { _, cell in
                            RichText(runs: cell.inlines, font: .footnote,
                                     color: cell.highlighted ? Theme.gold : Theme.bodyText,
                                     strongColor: Theme.text)
                                .fontWeight(cell.highlighted ? .semibold : nil)
                                .padding(.horizontal, 10)
                                .padding(.vertical, 8)
                                .frame(width: columnWidth, alignment: .leading)
                                .frame(maxHeight: .infinity, alignment: .topLeading)
                                .background(rowIndex % 2 == 1 ? Color.white.opacity(0.02) : Color.clear)
                        }
                    }
                    Rectangle().fill(Theme.lineSoft).frame(height: 1)
                        .gridCellUnsizedAxes(.horizontal)
                }
            }
        }
        .background(
            GeometryReader { proxy in
                Color.clear
                    .onAppear { availableWidth = proxy.size.width }
                    .onChange(of: proxy.size.width) { _, width in availableWidth = width }
            }
        )
        .padding(.vertical, 4)
    }
}

struct CardBlockView: View {
    let tone: Tone?
    let title: Inlines
    let blocks: [Block]

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title.plainText.uppercased())
                .font(.caption.weight(.bold))
                .tracking(0.8)
                .foregroundColor(Theme.tone(tone))
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityAddTraits(.isHeader)
            BlockStack(blocks: blocks, context: .card, spacing: 6)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 8).fill(Theme.navyPanel))
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(Theme.border, lineWidth: 1))
        .overlay(alignment: .top) {
            UnevenRoundedRectangle(topLeadingRadius: 8, topTrailingRadius: 8)
                .fill(Theme.tone(tone))
                .frame(height: 3)
        }
    }
}

struct CalloutBlockView: View {
    let kind: String
    let label: String
    let blocks: [Block]

    var body: some View {
        let colors = Theme.callout(kind)
        VStack(alignment: .leading, spacing: 6) {
            Label {
                Text(label.uppercased())
                    .font(.caption2.weight(.heavy))
                    .tracking(1.2)
                    .fixedSize(horizontal: false, vertical: true)
            } icon: {
                Image(systemName: Theme.calloutIcon(kind))
                    .font(.caption2)
            }
            .foregroundColor(colors.accent)
            .accessibilityAddTraits(.isHeader)
            BlockStack(blocks: blocks, context: .callout, spacing: 8)
        }
        .padding(.vertical, 14)
        .padding(.horizontal, 15)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(colors.fill)
        .overlay(alignment: .leading) {
            Rectangle().fill(colors.accent).frame(width: 4)
        }
        .clipShape(RoundedRectangle(cornerRadius: 6))
    }
}

struct AlgorithmBlockView: View {
    let steps: [AlgorithmStep]

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            ForEach(Array(steps.enumerated()), id: \.offset) { _, step in
                VStack(alignment: .leading, spacing: 6) {
                    HStack(alignment: .top, spacing: 12) {
                        Text(step.n)
                            .font(.caption2.weight(.heavy))
                            .foregroundColor(Theme.navyDark)
                            .frame(width: 22, height: 22)
                            .background(Circle().fill(Theme.gold))
                            .accessibilityLabel("Step \(step.n)")
                        RichText(runs: step.inlines, font: .footnote, color: Theme.algoText, strongColor: Theme.text)
                    }
                    ForEach(Array(step.outcomes.enumerated()), id: \.offset) { _, outcome in
                        HStack(alignment: .firstTextBaseline, spacing: 6) {
                            Image(systemName: "arrow.turn.down.right")
                                .font(.caption2)
                                .accessibilityHidden(true)
                            RichText(runs: outcome, font: .caption.italic(), color: Theme.gold)
                        }
                        .foregroundColor(Theme.gold)
                        .padding(.leading, 34)
                    }
                }
            }
        }
        .padding(.vertical, 16)
        .padding(.horizontal, 14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 8).fill(Theme.panelDeep))
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(Theme.lineStrong, lineWidth: 1))
    }
}

struct FindingBlockView: View {
    let name: Inlines
    let detail: Inlines

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(name.plainText.uppercased())
                .font(.caption.weight(.bold))
                .tracking(0.7)
                .foregroundColor(Theme.gold)
                .fixedSize(horizontal: false, vertical: true)
            RichText(runs: detail, font: .footnote, color: Theme.cardText)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 6).fill(Theme.navyPanel))
        .overlay(RoundedRectangle(cornerRadius: 6).stroke(Theme.border, lineWidth: 1))
        .accessibilityElement(children: .combine)
    }
}

struct StatsBlockView: View {
    let items: [StatItem]

    var body: some View {
        FlowLayout(spacing: 8) {
            ForEach(Array(items.enumerated()), id: \.offset) { _, item in
                VStack(spacing: 2) {
                    Text(InlineText.attributed(item.value))
                        .font(.title3.weight(.heavy))
                        .foregroundColor(Theme.gold)
                    Text(InlineText.attributed(item.label))
                        .font(.caption2)
                        .textCase(.uppercase)
                        .foregroundColor(Theme.textMuted)
                        .multilineTextAlignment(.center)
                        .fixedSize(horizontal: false, vertical: true)
                }
                .frame(minWidth: 72)
                .padding(.vertical, 7)
                .padding(.horizontal, 11)
                .background(RoundedRectangle(cornerRadius: 6).fill(Theme.statBg))
                .overlay(RoundedRectangle(cornerRadius: 6).stroke(Theme.lineStrong, lineWidth: 1))
                .accessibilityElement(children: .combine)
            }
        }
    }
}

struct ProbeViewBlockView: View {
    let tone: Tone
    let name: Inlines
    let detail: Inlines

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(name.plainText)
                .font(.footnote.weight(.bold))
                .foregroundColor(Theme.text)
                .fixedSize(horizontal: false, vertical: true)
            RichText(runs: detail, font: .footnote, color: Theme.textDim)
        }
        .padding(.vertical, 12)
        .padding(.horizontal, 16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Theme.statBg)
        .overlay(alignment: .leading) {
            Rectangle().fill(Theme.tone(tone)).frame(width: 3)
        }
        .clipShape(UnevenRoundedRectangle(bottomTrailingRadius: 6, topTrailingRadius: 6))
        .accessibilityElement(children: .combine)
    }
}

struct ImageBlockView: View {
    let image: ImageBlock
    @AppStorage(DataStore.imageLabelsKey) private var labelsByDefault = true
    @State private var labelsOverride: Bool?
    @State private var zoomed = false

    private var showLabels: Bool { labelsOverride ?? labelsByDefault }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Group {
                if UIImage(named: image.asset) != nil {
                    LabeledImage(image: image, showLabels: showLabels)
                } else {
                    Rectangle().fill(Theme.panelDeep)
                        .aspectRatio(image.aspectRatio, contentMode: .fit)
                        .overlay(Image(systemName: "photo").foregroundColor(Theme.textMuted))
                }
            }
            .accessibilityLabel(image.alt.isEmpty ? image.caption.plainText : image.alt)
            .accessibilityAddTraits(.isImage)
            .accessibilityHint("Double-tap to zoom")
            .onTapGesture { zoomed = true }

            if image.labels != nil {
                Button(showLabels ? "Hide labels" : "Show labels") { labelsOverride = !showLabels }
                    .font(.footnote.weight(.semibold))
                    .foregroundColor(Theme.textDim)
                    .frame(maxWidth: .infinity, minHeight: 44)
                    .background(Theme.navyPanel)
            }

            if !image.caption.isEmpty {
                RichText(runs: image.caption, font: .caption2, color: Theme.textMuted)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 6)
                    .background(Theme.panelDeep)
                    .accessibilityHidden(!image.alt.isEmpty && image.alt == image.caption.plainText)
            }
        }
        .clipShape(RoundedRectangle(cornerRadius: 8))
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(Theme.lineSoft, lineWidth: 1))
        .frame(maxWidth: image.maxWidth.map { CGFloat($0) } ?? .infinity)
        .frame(maxWidth: .infinity)
        .fullScreenCover(isPresented: $zoomed) {
            ZoomableImageView(image: image, showLabels: showLabels)
        }
    }
}

/// The scan with its optional label layer on top.
struct LabeledImage: View {
    let image: ImageBlock
    let showLabels: Bool

    var body: some View {
        Image(image.asset)
            .resizable()
            .aspectRatio(image.aspectRatio, contentMode: .fit)
            .overlay {
                if showLabels, let labels = image.labels {
                    Image(labels).resizable().accessibilityHidden(true)
                }
            }
    }
}

struct ZoomableImageView: View {
    let image: ImageBlock
    let showLabels: Bool
    @Environment(\.dismiss) private var dismiss
    @State private var scale: CGFloat = 1
    @State private var lastScale: CGFloat = 1
    @State private var offset: CGSize = .zero
    @State private var lastOffset: CGSize = .zero

    var body: some View {
        ZStack(alignment: .topTrailing) {
            Color.black.ignoresSafeArea()
            VStack(spacing: 12) {
                Spacer(minLength: 0)
                LabeledImage(image: image, showLabels: showLabels)
                    .scaleEffect(scale)
                    .offset(offset)
                    .gesture(
                        MagnifyGesture()
                            .onChanged { scale = min(max(lastScale * $0.magnification, 1), 6) }
                            .onEnded { _ in lastScale = scale; if scale == 1 { resetPan() } }
                            .simultaneously(with: DragGesture()
                                .onChanged { value in
                                    guard scale > 1 else { return }
                                    offset = CGSize(width: lastOffset.width + value.translation.width,
                                                    height: lastOffset.height + value.translation.height)
                                }
                                .onEnded { _ in lastOffset = offset })
                    )
                    .onTapGesture(count: 2) {
                        withAnimation(.spring) {
                            if scale > 1 { scale = 1; lastScale = 1; resetPan() } else { scale = 2.5; lastScale = 2.5 }
                        }
                    }
                    .accessibilityLabel(image.alt)
                Spacer(minLength: 0)
                if !image.caption.isEmpty {
                    RichText(runs: image.caption, font: .footnote, color: Theme.text)
                        .padding(.horizontal)
                        .padding(.bottom, 8)
                }
            }
            Button {
                dismiss()
            } label: {
                Image(systemName: "xmark.circle.fill")
                    .font(.title)
                    .symbolRenderingMode(.hierarchical)
                    .foregroundColor(.white)
            }
            .padding()
            .accessibilityLabel("Close")
        }
    }

    private func resetPan() {
        offset = .zero
        lastOffset = .zero
    }
}

struct GridBlockView: View {
    let columns: Int
    let items: [Block]
    let context: BlockContext
    @Environment(\.horizontalSizeClass) private var sizeClass

    var body: some View {
        // Phones get one column, as mobile.css does for the PWA.
        let count = sizeClass == .compact ? 1 : columns
        LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 12, alignment: .top), count: count),
                  alignment: .leading, spacing: 12) {
            ForEach(Array(items.enumerated()), id: \.offset) { _, item in
                BlockView(block: item, context: context)
            }
        }
    }
}

struct ReferenceBlockView: View {
    let n: Int
    let inlines: Inlines

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 6) {
            Text("\(n).")
                .font(.footnote.weight(.semibold).monospacedDigit())
                .foregroundColor(Theme.gold)
            RichText(runs: inlines, font: .footnote, color: Theme.bodyText)
        }
    }
}
