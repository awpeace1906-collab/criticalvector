import SwiftUI

struct SectionDetailView: View {
    @EnvironmentObject var store: DataStore
    let sectionID: String

    @AppStorage(DataStore.nativeRendererKey) private var nativeRenderer = true
    @State private var webHeight: CGFloat = 200
    @State private var scrollTarget: String?
    @State private var activeSubID: String?
    @State private var citation: CitationSelection?

    var body: some View {
        Group {
            if nativeRenderer, let section = store.nativeSection(sectionID) {
                nativeBody(section)
            } else {
                webBody
            }
        }
        .background(Theme.navyBg.ignoresSafeArea())
        .navigationTitle(store.meta(for: sectionID).map { "\($0.num) · \($0.title)" } ?? "Section")
        .navigationBarTitleDisplayMode(.inline)
        .id(sectionID)
    }

    // MARK: Native

    private func nativeBody(_ section: NativeSection) -> some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 12) {
                    VStack(alignment: .leading, spacing: 0) {
                        if let meta = store.meta(for: sectionID) {
                            header(meta)
                        }
                        if let navSection = store.navSection(for: sectionID), !navSection.subsections.isEmpty {
                            subnav(navSection.subsections) { id in
                                withAnimation { proxy.scrollTo(id, anchor: .top) }
                            }
                        }
                    }
                    ForEach(IdentifiedBlock.list(section.blocks)) { item in
                        BlockView(block: item.block)
                    }
                    if let neighbors = store.neighbors(of: sectionID) {
                        prevNext(neighbors)
                    }
                }
                .padding(16)
            }
        }
        .environment(\.openURL, OpenURLAction { url in
            guard url.scheme == InlineText.citationScheme else { return .systemAction }
            let refs = url.lastPathComponent.split(separator: ",").compactMap { Int($0) }
            citation = CitationSelection(refs: refs)
            return .handled
        })
        .sheet(item: $citation) { selection in
            CitationSheet(refs: selection.refs)
                .presentationDetents([.medium, .large])
                .environmentObject(store)
        }
    }

    // MARK: Web (fallback until every section is checked natively)

    private var webBody: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                if let meta = store.meta(for: sectionID) {
                    header(meta)
                }

                if let navSection = store.navSection(for: sectionID), !navSection.subsections.isEmpty {
                    subnav(navSection.subsections) { id in scrollTarget = id }
                }

                WebContentView(sectionID: sectionID, height: $webHeight, scrollTarget: $scrollTarget)
                    .frame(height: webHeight)
                    .padding(.top, 8)

                if let neighbors = store.neighbors(of: sectionID) {
                    prevNext(neighbors)
                }
            }
            .padding(16)
        }
    }

    private func header(_ meta: SectionMeta) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .center, spacing: 10) {
                Text(meta.num)
                    .font(.system(size: 12, weight: .heavy))
                    .foregroundColor(Theme.navyDark)
                    .frame(width: 30, height: 30)
                    .background(Circle().fill(Theme.gold))
                Text(meta.title)
                    .font(.system(size: 21, weight: .bold))
                    .foregroundColor(.white)
            }
            if !meta.desc.isEmpty {
                Text(meta.desc)
                    .font(.system(size: 13))
                    .foregroundColor(Theme.textMuted)
                    .padding(.leading, 40)
            }
        }
    }

    private func subnav(_ subs: [NavSubsection], onSelect: @escaping (String) -> Void) -> some View {
        FlowLayout(spacing: 6) {
            ForEach(subs) { sub in
                Button {
                    activeSubID = sub.id
                    onSelect(sub.id)
                } label: {
                    Text(sub.label)
                        .font(.system(size: 12))
                        .foregroundColor(activeSubID == sub.id ? Theme.gold : Theme.textDim)
                        .padding(.horizontal, 12)
                        .padding(.vertical, 6)
                        .background(
                            Capsule()
                                .fill(activeSubID == sub.id ? Theme.gold.opacity(0.08) : Theme.navyPanel)
                        )
                        .overlay(
                            Capsule().stroke(activeSubID == sub.id ? Theme.gold : Theme.border, lineWidth: 1)
                        )
                }
            }
        }
        .padding(.top, 18)
        .padding(.bottom, 6)
    }

    private func prevNext(_ neighbors: (prev: SectionMeta, next: SectionMeta)) -> some View {
        HStack(spacing: 8) {
            NavigationLink(value: neighbors.prev.id) {
                pnButton(label: "← Previous", title: neighbors.prev.title, alignment: .leading)
            }
            NavigationLink(value: neighbors.next.id) {
                pnButton(label: "Next →", title: neighbors.next.title, alignment: .trailing)
            }
        }
        .padding(.top, 26)
    }

    private func pnButton(label: String, title: String, alignment: HorizontalAlignment) -> some View {
        VStack(alignment: alignment, spacing: 3) {
            Text(label)
                .font(.system(size: 9.5, weight: .bold))
                .foregroundColor(Theme.textMuted)
                .textCase(.uppercase)
            Text(title)
                .font(.system(size: 12, weight: .semibold))
                .foregroundColor(Theme.gold)
                .multilineTextAlignment(alignment == .leading ? .leading : .trailing)
        }
        .frame(maxWidth: .infinity, alignment: alignment == .leading ? .leading : .trailing)
        .padding(12)
        .background(RoundedRectangle(cornerRadius: 8).fill(Theme.navyPanel))
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(Theme.border, lineWidth: 1))
    }
}

struct CitationSelection: Identifiable {
    let refs: [Int]
    var id: String { refs.map(String.init).joined(separator: ",") }
}

/// The references behind a tapped citation number, from Section 18.
struct CitationSheet: View {
    @EnvironmentObject var store: DataStore
    @Environment(\.dismiss) private var dismiss
    let refs: [Int]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    ForEach(refs, id: \.self) { n in
                        if let inlines = store.reference(n) {
                            ReferenceBlockView(n: n, inlines: inlines)
                        } else {
                            Text("Reference \(n) not found.")
                                .font(.footnote)
                                .foregroundColor(Theme.textMuted)
                        }
                    }
                }
                .padding(16)
            }
            .background(Theme.navyBg.ignoresSafeArea())
            .navigationTitle(refs.count == 1 ? "Reference" : "References")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }
}

/// Simple wrapping horizontal layout for subsection pills.
struct FlowLayout: Layout {
    var spacing: CGFloat = 6

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.width ?? .infinity
        let itemProposal = ProposedViewSize(width: proposal.width, height: nil)
        var x: CGFloat = 0, y: CGFloat = 0, rowHeight: CGFloat = 0, widest: CGFloat = 0
        for view in subviews {
            let size = view.sizeThatFits(itemProposal)
            if x + size.width > width, x > 0 {
                x = 0
                y += rowHeight + spacing
                rowHeight = 0
            }
            x += size.width + spacing
            widest = max(widest, x - spacing)
            rowHeight = max(rowHeight, size.height)
        }
        return CGSize(width: proposal.width ?? widest, height: y + rowHeight)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let itemProposal = ProposedViewSize(width: bounds.width, height: nil)
        var x: CGFloat = bounds.minX, y: CGFloat = bounds.minY, rowHeight: CGFloat = 0
        for view in subviews {
            let size = view.sizeThatFits(itemProposal)
            if x + size.width > bounds.maxX, x > bounds.minX {
                x = bounds.minX
                y += rowHeight + spacing
                rowHeight = 0
            }
            view.place(at: CGPoint(x: x, y: y), proposal: ProposedViewSize(size))
            x += size.width + spacing
            rowHeight = max(rowHeight, size.height)
        }
    }
}
