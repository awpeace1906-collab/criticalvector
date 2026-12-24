import SwiftUI
import UIKit

// eFAST sweep viewer. Same data as sweeps.js in the web app: frame sheets and
// labels written by tools/sweeps/build.py into Resources/native.

struct SweepClip: Decodable, Identifiable {
    struct Stop: Decodable { let name: String; let frame: Int; let text: [String: String] }
    struct Label: Decodable { let t: String; let k: String; let f: Int; let p: [[Double]] }
    struct Finding: Decodable { let id: String; let name: String; let sheet: String; let labels: [Label] }

    var id = ""
    let tab: String
    let title: String
    let how: String
    let ends: [String]
    let frames: Int
    let cols: Int
    let w: Int
    let h: Int
    let loop: Bool
    let stops: [Stop]
    let states: [Finding]

    private enum CodingKeys: String, CodingKey { case tab, title, how, ends, frames, cols, w, h, loop, stops, states }

    static let order = ["ruq", "luq", "heart", "pelvis-long-f", "pelvis-short-f", "pelvis-long-m", "pelvis-short-m", "lung"]

    static func loadAll() -> [SweepClip] {
        guard let url = DataStore.nativeFileURL("sweeps"), let data = try? Data(contentsOf: url),
              let all = try? JSONDecoder().decode([String: SweepClip].self, from: data) else { return [] }
        return order.compactMap { id in
            guard var clip = all[id] else { return nil }
            clip.id = id
            return clip
        }
    }

    static func sheet(_ name: String) -> CGImage? {
        guard let base = DataStore.nativeFileURL("sweeps")?.deletingLastPathComponent() else { return nil }
        return UIImage(contentsOfFile: base.appendingPathComponent("sweeps").appendingPathComponent(name).path)?.cgImage
    }

    func nearestStop(to frame: Int) -> Int {
        stops.indices.min { abs(stops[$0].frame - frame) < abs(stops[$1].frame - frame) } ?? 0
    }
}

struct SweepViewer: View {
    @AppStorage(DataStore.imageLabelsKey) private var labelsByDefault = true
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var clips: [SweepClip] = []
    @State private var clipIndex = 0
    @State private var finding = 0
    @State private var frame = 0
    @State private var direction = 1
    @State private var playing = false
    @State private var labelsOverride: Bool?
    @State private var sheet: CGImage?
    @State private var seen: [String: Set<Int>] = [:]

    private var showLabels: Bool { labelsOverride ?? labelsByDefault }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            if clips.indices.contains(clipIndex) {
                content(clips[clipIndex])
            }
        }
        .padding(12)
        .background(RoundedRectangle(cornerRadius: 10).fill(Theme.navyDark))
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(Theme.border, lineWidth: 1))
        .onAppear { if clips.isEmpty { clips = SweepClip.loadAll(); select(0) } }
        .onDisappear { playing = false }
        .task(id: playing) { await run() }
    }

    @ViewBuilder
    private func content(_ clip: SweepClip) -> some View {
        let state = clip.states[min(finding, clip.states.count - 1)]
        let stopIndex = clip.nearestStop(to: frame)
        let stop = clip.stops[stopIndex]
        let done = seen[clip.id + state.id] ?? []

        LazyVGrid(columns: [GridItem(.adaptive(minimum: 104), spacing: 6)], spacing: 6) {
            ForEach(clips.indices, id: \.self) { i in
                choice(clips[i].tab, selected: i == clipIndex) { select(i) }
                    .accessibilityLabel(clips[i].title)
            }
        }
        (Text(clip.title + ". ").bold() + Text(clip.how))
            .font(.subheadline)
            .foregroundColor(Theme.text)
            .fixedSize(horizontal: false, vertical: true)
        HStack(spacing: 6) {
            ForEach(clip.states.indices, id: \.self) { i in
                choice(clip.states[i].name, selected: i == finding) { finding = i; loadSheet() }
            }
        }
        SweepCanvas(clip: clip, state: state, frame: frame, sheet: sheet, showLabels: showLabels)
            .aspectRatio(CGFloat(clip.w) / CGFloat(clip.h), contentMode: .fit)
            .clipShape(RoundedRectangle(cornerRadius: 8))
            .accessibilityElement()
            .accessibilityAddTraits(.isImage)
            .accessibilityLabel("\(clip.title), \(state.name). \(stop.name): \(stop.text[state.id] ?? "")")
        HStack(spacing: 10) {
            choice(playing ? "Pause" : "Play", selected: false) { playing.toggle() }
                .frame(width: 76)
            if !clip.loop {
                VStack(spacing: 0) {
                    Slider(value: Binding(get: { Double(frame) }, set: { playing = false; show(Int($0.rounded())) }),
                           in: 0...Double(clip.frames - 1), step: 1)
                        .tint(Theme.gold)
                        .accessibilityLabel("Probe position along the sweep")
                        .accessibilityValue(stop.name)
                    HStack {
                        Text(clip.ends[0])
                        Spacer()
                        Text(clip.ends[1])
                    }
                    .font(.caption)
                    .foregroundColor(Theme.textDim)
                }
            } else {
                Spacer(minLength: 0)
            }
            choice(showLabels ? "Hide labels" : "Show labels", selected: false) { labelsOverride = !showLabels }
                .frame(width: 108)
        }
        VStack(alignment: .leading, spacing: 4) {
            Text(stop.name).font(.subheadline.weight(.bold))
            Text(stop.text[state.id] ?? "").font(.subheadline)
                .fixedSize(horizontal: false, vertical: true)
        }
        .foregroundColor(Theme.text)
        if clip.stops.count > 1 {
            VStack(spacing: 6) {
                ForEach(clip.stops.indices, id: \.self) { i in
                    choice("\(i + 1). \(clip.stops[i].name)" + (done.contains(i) ? " ✓" : ""), selected: i == stopIndex) {
                        playing = false
                        show(clip.stops[i].frame)
                    }
                }
            }
            Text(done.count == clip.stops.count ? "All checkpoints seen in this window"
                                                : "Checkpoints seen: \(done.count) of \(clip.stops.count)")
                .font(.footnote)
                .foregroundColor(Theme.textDim)
        }
    }

    private func choice(_ title: String, selected: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(title)
                .font(.footnote.weight(.semibold))
                .foregroundColor(Theme.text)
                .frame(maxWidth: .infinity, minHeight: 44)
                .background(RoundedRectangle(cornerRadius: 8).fill(Theme.navyPanel))
                .overlay(RoundedRectangle(cornerRadius: 8).stroke(selected ? Theme.gold : Theme.border, lineWidth: selected ? 2 : 1))
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    private func select(_ index: Int) {
        guard clips.indices.contains(index) else { return }
        playing = false
        clipIndex = index
        finding = 0
        direction = 1
        loadSheet()
        show(0)
        if clips[index].loop && !reduceMotion { playing = true }
    }

    private func loadSheet() {
        sheet = SweepClip.sheet(clips[clipIndex].states[finding].sheet)
        show(frame)
    }

    private func show(_ newFrame: Int) {
        let clip = clips[clipIndex]
        frame = min(max(newFrame, 0), clip.frames - 1)
        let i = clip.nearestStop(to: frame)
        if abs(clip.stops[i].frame - frame) <= 1 {
            seen[clip.id + clip.states[finding].id, default: []].insert(i)
        }
    }

    private func run() async {
        while playing && !Task.isCancelled {
            let clip = clips[clipIndex]
            try? await Task.sleep(for: .milliseconds(clip.loop ? 90 : 130))
            guard playing, !Task.isCancelled else { return }
            if clip.loop {
                show((frame + 1) % clip.frames)
            } else {
                if frame + direction > clip.frames - 1 || frame + direction < 0 { direction *= -1 }
                show(frame + direction)
            }
        }
    }
}

/// One frame of the sheet with its labels: organ names in place, everything else
/// in the top corners with a line to the anatomy.
private struct SweepCanvas: View {
    let clip: SweepClip
    let state: SweepClip.Finding
    let frame: Int
    let sheet: CGImage?
    let showLabels: Bool

    private struct Mark { let text: String; let kind: String; let point: CGPoint; let left: Bool }

    private var marks: [Mark] {
        state.labels.compactMap { l in
            guard frame >= l.f, frame < l.f + l.p.count else { return nil }
            let here = l.p[frame - l.f]
            let mean = l.p.reduce(0) { $0 + $1[0] } / Double(l.p.count)
            return Mark(text: l.t, kind: l.k, point: CGPoint(x: here[0], y: here[1]), left: mean < 0.5)
        }
    }

    private func color(_ kind: String) -> Color {
        switch kind {
        case "in": return Color(hex: "#5fd6cb")
        case "hot": return Color(hex: "#ff8f8a")
        default: return Color(hex: "#f4b942")
        }
    }

    var body: some View {
        Canvas { context, size in
            context.fill(Path(CGRect(origin: .zero, size: size)), with: .color(.black))
            let source = CGRect(x: (frame % clip.cols) * clip.w, y: (frame / clip.cols) * clip.h, width: clip.w, height: clip.h)
            if let crop = sheet?.cropping(to: source) {
                context.draw(Image(decorative: crop, scale: 1), in: CGRect(origin: .zero, size: size))
                if showLabels { drawLabels(in: &context, size: size) }
            }
            context.draw(Text("Simulated, not a patient scan").font(.system(size: 10, weight: .semibold)).foregroundColor(Color(white: 0.75)),
                         at: CGPoint(x: size.width - 6, y: size.height - 5), anchor: .bottomTrailing)
        }
    }

    private func drawLabels(in context: inout GraphicsContext, size: CGSize) {
        let fontSize = max(11, min(15, size.width / 38))
        let all = marks
        for m in all where m.kind == "in" {
            let t = context.resolve(Text(m.text).font(.system(size: fontSize, weight: .bold)).foregroundColor(color("in")))
            let half = t.measure(in: size).width / 2
            let x = min(max(m.point.x * size.width, half + 3), size.width - half - 3)
            put(t, at: CGPoint(x: x, y: m.point.y * size.height), anchor: .center, in: &context, size: size)
        }
        for left in [true, false] {
            var y = size.height * 0.02
            let side = all.filter { $0.kind != "in" && $0.left == left }
                .sorted { left ? $0.point.x > $1.point.x : $0.point.x < $1.point.x }
            for m in side {
                let t = context.resolve(Text(m.text).font(.system(size: fontSize, weight: .bold)).foregroundColor(color(m.kind)))
                let box = t.measure(in: CGSize(width: size.width * 0.33, height: size.height))
                let target = CGPoint(x: m.point.x * size.width, y: m.point.y * size.height)
                var line = Path()
                line.move(to: CGPoint(x: left ? box.width + 10 : size.width - box.width - 10, y: y + box.height / 2))
                line.addLine(to: target)
                context.stroke(line, with: .color(.black.opacity(0.75)), lineWidth: 4)
                context.stroke(line, with: .color(color(m.kind)), lineWidth: 1.6)
                context.fill(Path(ellipseIn: CGRect(x: target.x - 3, y: target.y - 3, width: 6, height: 6)), with: .color(color(m.kind)))
                let rect = CGRect(x: left ? 6 : size.width - box.width - 6, y: y, width: box.width, height: box.height)
                context.fill(Path(roundedRect: rect.insetBy(dx: -3, dy: -1), cornerRadius: 3), with: .color(.black.opacity(0.6)))
                context.draw(t, in: rect)
                y += box.height + fontSize * 0.5
            }
        }
    }

    private func put(_ text: GraphicsContext.ResolvedText, at point: CGPoint, anchor: UnitPoint, in context: inout GraphicsContext, size: CGSize) {
        let box = text.measure(in: size)
        let rect = CGRect(x: point.x - box.width * anchor.x, y: point.y - box.height * anchor.y, width: box.width, height: box.height)
        context.fill(Path(roundedRect: rect.insetBy(dx: -3, dy: -1), cornerRadius: 3), with: .color(.black.opacity(0.55)))
        context.draw(text, in: rect)
    }
}
