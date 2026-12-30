import Cocoa

// Vector paths use a 100-point square with the origin at the lower left.
enum Emblem {
    case hearth, battle, combined

    func image(size: CGFloat, template: Bool = false) -> NSImage {
        let icon = NSImage(size:NSSize(width:size,height:size),flipped:false) { rect in
            NSGraphicsContext.saveGraphicsState()
            defer { NSGraphicsContext.restoreGraphicsState() }
            let transform = NSAffineTransform()
            transform.scale(by:rect.width/100)
            transform.concat()
            draw(template:template)
            return true
        }
        icon.isTemplate = template
        icon.accessibilityDescription = self == .battle ? "Battlegrounds" : "Hearthstone"
        return icon
    }

    private func draw(template: Bool) {
        func color(_ rgb:Int) -> NSColor {
            NSColor(srgbRed:CGFloat(rgb>>16)/255,green:CGFloat(rgb>>8 & 255)/255,
                    blue:CGFloat(rgb & 255)/255,alpha:1)
        }
        func shape(_ points:[(CGFloat,CGFloat)]) -> NSBezierPath {
            let p = NSBezierPath()
            for (i,v) in points.enumerated() {
                let point = NSPoint(x:v.0,y:v.1)
                if i == 0 { p.move(to:point) } else { p.line(to:point) }
            }
            p.close()
            return p
        }
        func paint(_ p:NSBezierPath, _ top:Int, _ bottom:Int, edge:Int = 0x351737, width:CGFloat = 2) {
            NSGradient(starting:color(bottom),ending:color(top))!.draw(in:p,angle:90)
            color(edge).setStroke()
            p.lineWidth = width
            p.lineJoinStyle = .round
            p.stroke()
        }
        func inset(_ factor:CGFloat) {
            let transform = NSAffineTransform()
            transform.translateX(by:50,yBy:50)
            transform.scale(by:factor)
            transform.translateX(by:-50,yBy:-50)
            transform.concat()
        }
        func disc(_ r:CGFloat) -> NSBezierPath {
            NSBezierPath(ovalIn:NSRect(x:50-r,y:50-r,width:2*r,height:2*r))
        }
        if self == .combined {
            let tile = NSBezierPath(roundedRect:NSRect(x:5,y:5,width:90,height:90),xRadius:20,yRadius:20)
            paint(tile,0x274269,0x0c1129,edge:0x415576,width:1)
            inset(0.84)
        }
        if self != .hearth {
            if !template {
                paint(shape([(50,96),(90,83),(86,38),(74,20),(50,3),(26,20),(14,38),(10,83)]),0xffee95,0xb65919)
                paint(shape([(50,88),(83,78),(79,40),(69,25),(50,12),(31,25),(21,40),(17,78)]),0xb336c9,0x371359)
            }
            for angle:CGFloat in [-45,45] {
                NSGraphicsContext.saveGraphicsState()
                let rotation = NSAffineTransform()
                rotation.translateX(by:50,yBy:50)
                rotation.rotate(byDegrees:angle)
                rotation.concat()
                if template {
                    NSColor.black.setFill()
                    shape([(0,61),(8,47),(6,-28),(19,-28),(19,-38),(5,-38),(6,-55),(-6,-55),(-5,-38),(-19,-38),(-19,-28),(-6,-28),(-8,47)]).fill()
                } else {
                    paint(shape([(0,63),(9,46),(6,-26),(-6,-26),(-9,46)]),0xffffff,0x8bcdf7)
                    color(0x6490c0).setFill()
                    shape([(0,58),(7,45),(4,-24),(0,-24)]).fill()
                    paint(shape([(-5,-29),(5,-29),(6,-52),(0,-58),(-6,-52)]),0xffda58,0xe77920)
                    paint(shape([(-20,-21),(0,-26),(20,-21),(17,-32),(0,-36),(-17,-32)]),0xffff99,0xd47a15)
                }
                NSGraphicsContext.restoreGraphicsState()
            }
            if self == .battle { return }
            inset(0.70)
        }
        let star = shape((0..<16).map { i -> (CGFloat,CGFloat) in
            let angle = CGFloat(i)*CGFloat.pi/8
            let radius:CGFloat = i%2 == 1 ? 32 : i%4 == 0 ? 49 : 43
            return (50+radius*cos(angle),50+radius*sin(angle))
        })
        if template {
            star.append(disc(26))
            star.windingRule = .evenOdd
            NSColor.black.setFill()
            star.fill()
        } else {
            paint(star,0xfff7a8,0xe37c15,edge:0x6a320a)
            paint(disc(32),0xffc234,0xffed90,edge:0x98460e)
            paint(disc(27),0x0dc4ff,0x1531a2,edge:0x172f65,width:3)
            color(0xc1ffff).setStroke()
        }
        let spiral = NSBezierPath()
        spiral.move(to:NSPoint(x:50,y:50))
        spiral.curve(to:NSPoint(x:38,y:51),controlPoint1:NSPoint(x:54,y:40),controlPoint2:NSPoint(x:37,y:39))
        spiral.curve(to:NSPoint(x:67,y:49),controlPoint1:NSPoint(x:39,y:70),controlPoint2:NSPoint(x:68,y:68))
        spiral.curve(to:NSPoint(x:39,y:31),controlPoint1:NSPoint(x:67,y:34),controlPoint2:NSPoint(x:53,y:26))
        spiral.lineWidth = template ? 8 : 5
        spiral.lineCapStyle = .round
        spiral.stroke()
    }

    static func writeIconSet(_ path:String) throws {
        for points in [16,32,128,256,512] {
            for scale in [1,2] {
                let pixels = points*scale
                let bitmap = NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:pixels,pixelsHigh:pixels,
                    bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
                NSGraphicsContext.saveGraphicsState()
                NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep:bitmap)
                let size = CGFloat(pixels)
                Emblem.combined.image(size:size).draw(in:NSRect(x:0,y:0,width:size,height:size))
                NSGraphicsContext.restoreGraphicsState()
                let suffix = scale == 2 ? "@2x" : ""
                let name = "icon_\(points)x\(points)\(suffix).png"
                try bitmap.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:path).appendingPathComponent(name))
            }
        }
    }
}
