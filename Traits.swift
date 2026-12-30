import SwiftUI

// Fixed corners let a player scan the same spot on each portrait.
enum Trait: String, CaseIterable {
    case taunt = "Taunt", divine = "Shield", reborn = "Reborn", death = "Deathrattle"

    var corner: Alignment {
        switch self {
        case .taunt: return .topLeading
        case .divine: return .topTrailing
        case .reborn: return .bottomLeading
        case .death: return .bottomTrailing
        }
    }
    var tint: Color {
        switch self {
        case .taunt: return Color(red:0.78,green:0.85,blue:0.95)
        case .divine: return Color(red:1,green:0.79,blue:0.19)
        case .reborn: return Color(red:0.18,green:0.91,blue:1)
        case .death: return .white
        }
    }
}

struct TraitBadges: View {
    let flags: [String]
    let size: CGFloat
    private let ink = Color(red:0.04,green:0.07,blue:0.12)

    @ViewBuilder func glyph(_ trait:Trait) -> some View {
        switch trait {
        case .taunt:
            Image(systemName:"shield.lefthalf.filled").resizable().scaledToFit().padding(1.5)
        case .divine:
            Circle().strokeBorder(trait.tint,lineWidth:1.5)
                .overlay(Image(systemName:"sparkle").resizable().padding(2.5))
        case .reborn:
            Image(systemName:"arrow.counterclockwise").resizable().scaledToFit()
                .fontWeight(.black).padding(1.5)
        case .death:
            Canvas { context, bounds in
                context.scaleBy(x:bounds.width/12,y:bounds.height/12)
                context.fill(Path(ellipseIn:CGRect(x:1.5,y:1.4,width:9,height:8)),with:.color(.white))
                context.fill(Path(CGRect(x:3.5,y:7,width:5,height:3.5)),with:.color(.white))
                for x:CGFloat in [3,6.5] {
                    context.fill(Path(ellipseIn:CGRect(x:x,y:4.5,width:2.5,height:2.8)),with:.color(ink))
                }
                for x:CGFloat in [4.8,6.5] {
                    context.fill(Path(CGRect(x:x,y:9,width:0.7,height:2)),with:.color(ink))
                }
            }
        }
    }

    var body:some View {
        let width = size >= 100 ? 26.0 : size >= 38 ? 14.0 : 12.0
        ZStack {
            ForEach(Trait.allCases,id:\.self) { trait in
                if flags.contains(trait.rawValue) {
                    glyph(trait).foregroundColor(trait.tint)
                        .frame(width:width,height:width)
                        .background(Circle().fill(ink))
                        .overlay(Circle().stroke(ink,lineWidth:1))
                        .frame(width:size,height:size,alignment:trait.corner)
                }
            }
        }.allowsHitTesting(false).accessibilityHidden(true)
    }
}

// Keep the live values separate from the printed card's base stats.
struct BoardMinion<Art: View>: View {
    let unit: Object
    let selected: Bool
    let art: Art
    private var flags: [String] { unit["flags"] as? [String] ?? [] }
    private var golden: Bool { unit["golden"] as? Bool == true }

    private func stat(_ value:Int, health:Bool) -> some View {
        let edge = health ? Color(red:1,green:0.56,blue:0.45) : gold
        let fill = health ? Color(red:0.76,green:0.06,blue:0.1) : Color(red:0.98,green:0.72,blue:0.12)
        return Text(String(value))
            .font(.system(size:12,weight:.black,design:.rounded))
            .foregroundColor(health ? .white : Color(red:0.18,green:0.09,blue:0.01))
            .lineLimit(1).minimumScaleFactor(0.5)
            .frame(width:20,height:16)
            .background(Capsule().fill(LinearGradient(colors:[fill,fill.opacity(0.83)],startPoint:.top,endPoint:.bottom)))
            .background(Capsule().fill(.black))
            .overlay(Capsule().stroke(edge,lineWidth:1))
            .overlay(Capsule().stroke(.black.opacity(0.85),lineWidth:1).padding(-1))
    }

    var body: some View {
        let metal = golden ? [Color.yellow,gold,Color.orange,gold] : [Color.white,muted,Color.gray,muted]
        ZStack(alignment:.top) {
            if flags.contains("Taunt") {
                Image(systemName:"shield.fill").resizable()
                    .foregroundStyle(LinearGradient(colors:metal,startPoint:.top,endPoint:.bottom))
                    .frame(width:46,height:57)
            }
            art.frame(width:40,height:51).clipShape(Ellipse())
                .overlay(Ellipse().stroke(Color.black,lineWidth:1))
                .padding(1.5)
                .overlay(Ellipse().stroke(LinearGradient(colors:metal,startPoint:.topLeading,endPoint:.bottomTrailing),lineWidth:2))
                .overlay(Ellipse().stroke(selected ? mint : .clear,lineWidth:1.6).padding(-1.5))
                .shadow(color:flags.contains("Shield") ? .yellow : .clear,radius:3)
                .padding(.top,2)
            TraitBadges(flags:flags,size:46)
            HStack(spacing:4) {
                stat(unit.num("atk"),health:false)
                stat(unit.num("hp"),health:true)
            }.padding(.top,47)
        }.frame(width:46,height:64).contentShape(Rectangle())
    }
}
