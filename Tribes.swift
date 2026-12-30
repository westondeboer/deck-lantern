import Cocoa
import ScreenCaptureKit
import Vision

enum LobbyReader {
    static let names = ["Aberration","Beast","Demon","Dragon","Elemental","Mech","Murloc","Naga","Pirate","Quilboar","Undead"]
    static let aliases: [String:String] = {
        var map = [String:String]()
        for name in names {
            map[name.lowercased()] = name
            map[name.lowercased()+"s"] = name
        }
        map["quillboar"] = "Quilboar"
        map["quillboars"] = "Quilboar"
        return map
    }()

    // Read in screen order. Never infer a lobby by subtracting banned tribes.
    static func parse(_ lines: [String]) -> Set<String>? {
        var found = Set<String>()
        var excluded = false
        var candidates = Set<Set<String>>()
        for line in lines {
            let words = line.lowercased().split(whereSeparator: { !$0.isLetter }).map(String.init)
            if words.contains(where: { ["not","unavailable","excluded","banned","missing","absent","inactive","disabled","out"].contains($0) }) {
                excluded = true
                found.removeAll()
                continue
            }
            if words.contains("available") || words.contains("included") || words.contains("active") ||
                line.lowercased().contains("in this game") {
                excluded = false
            }
            guard !excluded else { continue }
            let labels = ["minion","types","type","in","this","game","available","active","included","tribes","and","lobby","are","the"]
            let tribes = words.compactMap { aliases[$0] }
            guard words.allSatisfy({ aliases[$0] != nil || labels.contains($0) }) else {
                found.removeAll()
                continue
            }
            found.formUnion(tribes)
            if found.count > 5 { return nil }
            if found.count == 5 { candidates.insert(found) }
        }
        return candidates.count == 1 ? candidates.first : nil
    }

    static func recognize(_ image: CGImage) throws -> Set<String>? {
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .fast
        request.recognitionLanguages = ["en-US"]
        request.usesLanguageCorrection = false
        request.customWords = names + names.map { $0+"s" }
        try VNImageRequestHandler(cgImage: image).perform([request])
        let observations = (request.results ?? []).sorted { $0.boundingBox.midY > $1.boundingBox.midY }
        var rows = [[VNRecognizedTextObservation]]()
        for item in observations {
            if let last = rows.last?.first, abs(last.boundingBox.midY-item.boundingBox.midY) < last.boundingBox.height*0.5 {
                rows[rows.count-1].append(item)
            } else { rows.append([item]) }
        }
        // Split distant player labels from the lobby text on the same baseline.
        var lines = [String]()
        for row in rows {
            var line = ""
            var right: CGFloat = 0
            for item in row.sorted(by: { $0.boundingBox.minX < $1.boundingBox.minX }) {
                guard let text = item.topCandidates(1).first?.string else { continue }
                if !line.isEmpty && item.boundingBox.minX - right > 0.07 {
                    lines.append(line)
                    line = ""
                }
                line += " " + text
                right = item.boundingBox.maxX
            }
            lines.append(line)
        }
        return parse(lines)
    }

    @available(macOS 14.0, *)
    @MainActor static func read(pid: pid_t, eligible: () -> Bool) async throws -> Set<String>? {
        let content = try await SCShareableContent.excludingDesktopWindows(true, onScreenWindowsOnly:true)
        guard let window = content.windows.filter({
            $0.owningApplication?.processID == pid && $0.windowLayer == 0 && $0.frame.width >= 480 && $0.frame.height >= 320
        }).max(by: { $0.frame.width < $1.frame.width }), eligible() else { return nil }
        let config = SCStreamConfiguration()
        let scale = min(2,2400/window.frame.width)
        config.width = Int(window.frame.width*scale)
        config.height = Int(window.frame.height*scale)
        config.showsCursor = false
        let filter = SCContentFilter(desktopIndependentWindow:window)
        let image = try await SCScreenshotManager.captureImage(contentFilter:filter,configuration:config)
        guard eligible() else { return nil }
        return try await Task.detached(priority:.utility) { try recognize(image) }.value
    }
}
