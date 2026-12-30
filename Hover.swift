import SwiftUI
import Cocoa

// One local pointer check also works when the overlay passes clicks through.
struct HoverTarget: NSViewRepresentable {
    let unit: Object
    func makeNSView(context: Context) -> CardAnchor { CardAnchor() }
    func updateNSView(_ view: CardAnchor, context: Context) { view.unit = unit }
}

final class CardAnchor: NSView {
    var unit: Object = [:]
    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow()
        if window != nil { CardHover.shared.register(self) }
        else { CardHover.shared.remove(self) }
    }
}

@MainActor final class CardHover {
    static let shared = CardHover()
    private let anchors = NSHashTable<CardAnchor>.weakObjects()
    private var timer: Timer?
    private weak var current: CardAnchor?
    private var since = Date()
    private var signature = ""
    private lazy var panel: NSPanel = {
        let p = NSPanel(contentRect:.zero,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
        p.backgroundColor = .clear
        p.isOpaque = false
        p.ignoresMouseEvents = true
        p.hidesOnDeactivate = false
        p.hasShadow = true
        p.isReleasedWhenClosed = false
        p.level = .popUpMenu
        p.collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary,.ignoresCycle]
        return p
    }()

    func register(_ view: CardAnchor) {
        anchors.add(view)
        guard timer == nil else { return }
        timer = Timer.scheduledTimer(withTimeInterval:0.05,repeats:true) { _ in
            Task { @MainActor in CardHover.shared.update(at:NSEvent.mouseLocation) }
        }
    }

    func remove(_ view: CardAnchor) {
        anchors.remove(view)
        if view === current { dismiss() }
        if anchors.allObjects.isEmpty { timer?.invalidate(); timer = nil }
    }

    private func dismiss() {
        if !signature.isEmpty { panel.orderOut(nil) }
        signature = ""
        current = nil
    }

    func update(at point:NSPoint) {
        guard let anchor = anchors.allObjects.first(where: { v in
            guard let window = v.window, window.isVisible, window.frame.contains(point), !v.isHiddenOrHasHiddenAncestor else { return false }
            return v.visibleRect.contains(v.convert(window.convertPoint(fromScreen:point),from:nil))
        }), let window = anchor.window, let screen = window.screen else {
            dismiss()
            return
        }
        if current !== anchor {
            dismiss()
            current = anchor
            since = Date()
            return
        }
        guard Date().timeIntervalSince(since) >= 0.15 else { return }
        let card = Portrait(unit:anchor.unit)
        let key = card.tooltip + anchor.unit.str("art")
        if key != signature {
            let host = NSHostingView(rootView:card.detail)
            panel.contentView = host
            panel.setContentSize(host.fittingSize)
            signature = key
        }
        let area = screen.visibleFrame.insetBy(dx:6,dy:6)
        let size = panel.frame.size
        let left = window.frame.minX - size.width - 8
        let right = window.frame.maxX + 8
        let x = left >= area.minX ? left : right
        let center = window.convertToScreen(anchor.convert(anchor.bounds,to:nil)).midY
        let origin = NSPoint(x:max(area.minX,min(x,area.maxX-size.width)),
                             y:max(area.minY,min(center-size.height/2,area.maxY-size.height)))
        if panel.frame.origin != origin { panel.setFrameOrigin(origin) }
        if !panel.isVisible { panel.orderFrontRegardless() }
    }
}
