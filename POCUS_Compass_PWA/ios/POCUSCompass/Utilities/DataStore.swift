import Foundation
import SwiftUI

@MainActor
final class DataStore: ObservableObject {
    @Published var manifest: GuideManifest?
    @Published var sectionsMeta: [SectionMeta] = []
    @Published var sectionOrder: [String] = []

    private var metaByID: [String: SectionMeta] = [:]
    private var nativeCache: [String: NativeSection] = [:]
    private var referenceIndex: [Int: Inlines]?

    /// Settings switch: render sections natively (default) or in the legacy web view.
    static let nativeRendererKey = "nativeRenderer"
    static let imageLabelsKey = "imageLabels"

    init() {
        load()
    }

    private func load() {
        manifest = Self.decode(GuideManifest.self, resource: "manifest")
        sectionsMeta = Self.decode([SectionMeta].self, resource: "sections_meta") ?? []
        metaByID = Dictionary(uniqueKeysWithValues: sectionsMeta.map { ($0.id, $0) })
        sectionOrder = sectionsMeta.map { $0.id }
    }

    func meta(for id: String) -> SectionMeta? {
        metaByID[id]
    }

    func navSection(for id: String) -> NavSection? {
        manifest?.groups.flatMap { $0.sections }.first { $0.id == id }
    }

    func neighbors(of id: String) -> (prev: SectionMeta, next: SectionMeta)? {
        guard let idx = sectionOrder.firstIndex(of: id), !sectionOrder.isEmpty else { return nil }
        let prevIdx = (idx - 1 + sectionOrder.count) % sectionOrder.count
        let nextIdx = (idx + 1) % sectionOrder.count
        guard let prev = metaByID[sectionOrder[prevIdx]], let next = metaByID[sectionOrder[nextIdx]] else { return nil }
        return (prev, next)
    }

    /// Typed blocks for a section, from Resources/native/<id>.json. Nil when the
    /// file is missing or doesn't decode; the caller falls back to the web view.
    func nativeSection(_ id: String) -> NativeSection? {
        if let cached = nativeCache[id] { return cached }
        guard let url = Self.nativeFileURL(id), let data = try? Data(contentsOf: url) else { return nil }
        do {
            let section = try JSONDecoder().decode(NativeSection.self, from: data)
            nativeCache[id] = section
            return section
        } catch {
            #if DEBUG
            print("Native content for \(id) failed to decode: \(error)")
            #endif
            return nil
        }
    }

    /// A numbered reference (Section 18) for citation taps.
    func reference(_ n: Int) -> Inlines? {
        if referenceIndex == nil {
            var index: [Int: Inlines] = [:]
            for id in sectionOrder {
                for block in nativeSection(id)?.blocks ?? [] {
                    if case let .reference(number, inlines) = block { index[number] = inlines }
                }
            }
            referenceIndex = index
        }
        return referenceIndex?[n]
    }

    /// The native JSON sits in a folder reference (native/), so it keeps its
    /// subdirectory in the bundle; fall back to the root in case a project
    /// regeneration flattens it like content/.
    nonisolated static func nativeFileURL(_ id: String) -> URL? {
        Bundle.main.url(forResource: id, withExtension: "json", subdirectory: "native")
            ?? Bundle.main.url(forResource: id, withExtension: "json", subdirectory: "Resources/native")
            ?? Bundle.main.url(forResource: id, withExtension: "json")
    }

    /// Xcode's Copy Bundle Resources phase flattens the content/ tree, so every
    /// file lands at the bundle root rather than under content/sections/ etc.
    /// Filenames are globally unique (sNN.html, sNN-M.ext), so a flat lookup is safe.
    static func sectionFileURL(_ id: String) -> URL? {
        Bundle.main.url(forResource: id, withExtension: "html")
    }

    static func guideCSS() -> String {
        ["guide", "mobile"].compactMap { name -> String? in
            guard let url = Bundle.main.url(forResource: name, withExtension: "css") else { return nil }
            return try? String(contentsOf: url, encoding: .utf8)
        }.joined(separator: "\n")
    }

    private static func decode<T: Decodable>(_ type: T.Type, resource: String) -> T? {
        guard let url = Bundle.main.url(forResource: resource, withExtension: "json"),
              let data = try? Data(contentsOf: url) else { return nil }
        return try? JSONDecoder().decode(T.self, from: data)
    }
}
