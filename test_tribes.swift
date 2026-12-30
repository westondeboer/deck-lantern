import Cocoa

@main struct LobbyTests {
    @MainActor static func main() async throws {
        let list = "Beasts, Dragons, Mechs, Murlocs, Quilboar"
        let expected: Set<String> = ["Beast","Dragon","Mech","Murloc","Quilboar"]
        precondition(LobbyReader.parse(["In this game",list,"Not in this game","Pirates, Demons, Elementals, Undead, Naga"]) == expected)
        precondition(LobbyReader.parse(["Not available",list]) == nil)
        precondition(LobbyReader.parse(["Not in this game","Undead","Available","Beasts, Dragons","Mechs, Murlocs, Quilboar"]) == expected)
        precondition(LobbyReader.parse(["Summon a Beast","Dragons, Mechs, Murlocs, Quilboar"]) == nil)
        precondition(LobbyReader.parse([list+", Pirates"]) == nil)
        precondition(LobbyReader.parse(["Beasts, Dragons, Mechs, Murlocs, Beast"]) == nil)
        let image = NSImage(size:NSSize(width:1200,height:200))
        image.lockFocus()
        NSColor.black.setFill()
        NSRect(origin:.zero,size:image.size).fill()
        (list as NSString).draw(at:NSPoint(x:40,y:70),withAttributes:[.font:NSFont.boldSystemFont(ofSize:42),.foregroundColor:NSColor.white])
        image.unlockFocus()
        let cg = image.cgImage(forProposedRect:nil,context:nil,hints:nil)!
        let result = try await Task.detached { try LobbyReader.recognize(cg) }.value
        precondition(result == expected)
        print("Lobby parsing and synthetic OCR passed")
    }
}
