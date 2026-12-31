import Cocoa
import SwiftUI

typealias Object = [String:Any]
extension Dictionary where Key==String, Value==Any {
    func str(_ k:String)->String { self[k] as? String ?? "" }
    func num(_ k:String)->Int { self[k] as? Int ?? 0 }
    func rows(_ k:String)->[[Any]] { self[k] as? [[Any]] ?? [] }
}

let mint=Color(red:0.44,green:0.91,blue:0.76)
let gold=Color(red:1,green:0.81,blue:0.49)
let muted=Color(red:0.69,green:0.77,blue:0.81)
let modes=["Ranked","Quests","Coach","BG"]
let prefs=UserDefaults.standard
class Model: ObservableObject {
    @Published var data:Object=["message":"Reading Hearthstone logs…"]
    @Published var scale:CGFloat=1
    @Published var mode=0
    @Published var compact=false
    @Published var opponent=false
    @Published var tribes=Set<String>()
    var heroes:[Object] {bg["choices"] as? [Object] ?? []}
    @Published var review=0
    @Published var page=0
    @Published var showOpening = !prefs.bool(forKey:"disableOpening")
    var opening:Object { game["opening"] as? Object ?? [:] }
    var suggesting:Bool {showOpening && !inBG && mode != 3 && mode != 1 && game["choosing"] as? Bool == true && !opening.rows("picks").isEmpty}
    var inBG:Bool {game.str("mode")=="Battlegrounds"}
    var bg:Object {inBG ? game : [:]}
    var live:Bool {mode==2 && !inBG && ["Your turn","Their turn"].contains(game.str("status"))}
    var fighting:Bool {mode==3 && bg.str("status")=="Combat"}
    var width:CGFloat {
        mode == 3 && !compact && !fighting && !bg.isEmpty && heroes.isEmpty &&
            !["Complete","Choose hero"].contains(bg.str("status")) ? 390 : 292
    }
    var height:CGFloat {
        if mode==3 {
            if compact || fighting {return 54}
            if !heroes.isEmpty {return CGFloat(174+63*heroes.count)}
            if bg.isEmpty || bg.str("status")=="Complete" {return 104}
            let count=(bg["scout"] as? Object)?.rows("units").count ?? 0
            let board=(bg["mine"] as? [Object] ?? []).isEmpty ? 0 : 93
            let hint=board==0 ? 0 : 22
            let shop=(bg["shop"] as? Object ?? [:]).isEmpty ? 0 : 85
            return CGFloat((count == 0 ? 102 : 179)+board+hint+(board>0 ? 11 : 0)+shop)
        }
        if live && !compact {return 530}
        if suggesting && !compact {return 240+CGFloat(opening.rows("picks").count)*84}
        if compact { return mode>=2 || game.isEmpty ? 107 : 176 }
        if mode==2 { return history.isEmpty ? 188 : 620 }
        if game.isEmpty { return 245 }
        if mode==1 { return 540 }
        let count = opponent ? game.rows("events").filter{($0[1] as? Bool)==false}.count : game.rows("deck").count
        if opponent { return 236+CGFloat(min(15,max(1,count)))*30 }
        return 315+CGFloat(min(15,max(2,count)))*23
    }
    var game:Object { data["match"] as? Object ?? [:] }
    var history:[Object] { data["history"] as? [Object] ?? [] }
}
final class PanelHost: NSHostingView<Overlay> {
    override func acceptsFirstMouse(for event:NSEvent?) -> Bool { true }
}
final class HandleView: NSView {
    var drag: (NSEvent)->Void = {_ in}
    override func acceptsFirstMouse(for event:NSEvent?) -> Bool { true }
    override func mouseDown(with event:NSEvent) { drag(event) }
    override func mouseDragged(with event:NSEvent) { drag(event) }
    override func mouseUp(with event:NSEvent) { drag(event) }
    override func resetCursorRects() { addCursorRect(bounds,cursor:.openHand) }
}
struct Handle: NSViewRepresentable {
    let drag: (NSEvent)->Void
    func makeNSView(context:Context)->HandleView { HandleView() }
    func updateNSView(_ view:HandleView,context:Context){ view.drag=drag }
}
struct Portrait:View {
    let unit:Object
    var size:CGFloat=38
    var selected=false
    var flags:[String] {unit["flags"] as? [String] ?? []}
    var traitText:String {flags.map { $0 == "Shield" ? "Divine Shield" : $0 }.joined(separator:" · ")}
    var buffs:[String] {unit["buffs"] as? [String] ?? []}
    var tooltip:String {
        if !unit.str("power").isEmpty {return [unit.str("base"),unit.str("power"),unit.str("text")].joined(separator:"\n")}
        let prefix=unit["golden"] as? Bool == true ? "Golden " : ""
        let stats=unit.str("kind").isEmpty ? String(unit.num("atk"))+"/"+String(unit.num("hp")) : String(unit.num("price"))+" gold"
        let title=prefix+unit.str("name")+"  ·  "+stats
        let traits=traitText
        return ([title,unit.str("text"),traits]+buffs.prefix(6)+(buffs.count>6 ? ["More effects"] : [])).filter{!$0.isEmpty}.joined(separator:"\n")
    }
    static let cache=NSCache<NSString,NSImage>()
    var art:NSImage? {
        let key=unit.str("art")
        if let image=Self.cache.object(forKey:key as NSString){return image}
        let source=Bundle.main.url(forResource:key,withExtension:"jpg",subdirectory:"art") ?? PortraitPack.cached(key) ?? PortraitPack.cached(unit.str("fallback")) ??
            Bundle.main.url(forResource:unit.str("fallback"),withExtension:"jpg",subdirectory:"art")
        guard !key.isEmpty, let url=source,let image=NSImage(contentsOf:url) else{return nil}
        Self.cache.setObject(image,forKey:key as NSString)
        return image
    }
    var image:some View {
        Group {
            if let img=art {Image(nsImage:img).resizable().scaledToFill()}
            else {Text(String(unit.str("name").prefix(2))).bold().foregroundColor(muted)}
        }
    }
    var body:some View {
        Group {
            if unit["atk"] != nil && unit["hp"] != nil && unit.str("kind").isEmpty && unit.str("power").isEmpty {
                BoardMinion(unit:unit,selected:selected,art:image)
            } else {
                image.frame(width:size,height:size).clipShape(Circle())
                    .overlay(Circle().stroke(selected ? mint : unit["golden"] as? Bool == true ? gold : muted.opacity(0.45),lineWidth:selected ? 3 : 1))
                    .overlay(TraitBadges(flags:flags,size:size))
            }
        }.accessibilityLabel(tooltip).background(HoverTarget(unit:unit))
    }
    var detail: some View {
            VStack(spacing:9){
                image.frame(width:132,height:164).clipShape(Ellipse())
                    .overlay(Ellipse().strokeBorder(gold,lineWidth:2))
                    .overlay(TraitBadges(flags:flags,size:164))
                Text(unit.str("name")).bold()
                if !unit.str("power").isEmpty {Text(unit.str("power")).foregroundColor(gold)}
                else if unit.str("kind").isEmpty {Text("Attack \(unit.num("atk"))   ·   Health \(unit.num("hp"))").foregroundColor(gold)}
                else {Text("\(unit.num("price")) gold").foregroundColor(gold)}
                Text(unit.str("text")).fixedSize(horizontal:false,vertical:true)
                Text(traitText).foregroundColor(mint)
                if !buffs.isEmpty {
                    Divider()
                    ForEach(Array(buffs.prefix(6).enumerated()),id:\.offset) { _, buff in
                        Text(buff).font(.system(size:12)).fixedSize(horizontal:false,vertical:true)
                    }
                    if buffs.count > 6 { Text("+\(buffs.count-6) more effects").foregroundColor(muted) }
                }
            }.multilineTextAlignment(.center).font(.system(size:13)).foregroundColor(.white)
                .padding().frame(width:238).background(Color(red:0.06,green:0.11,blue:0.15))
                .clipShape(RoundedRectangle(cornerRadius:16))
                .overlay(RoundedRectangle(cornerRadius:16).strokeBorder(gold.opacity(0.8),lineWidth:2))
                .colorScheme(.dark)
    }
}
struct Overlay: View {
    var action:(Int)->Void = {_ in}
    var drag:(NSEvent)->Void = {_ in}
    @ObservedObject var model:Model
    var game:Object { model.game }
    var match:Object { model.history.indices.contains(model.review) ? model.history[model.review] : model.history.first ?? [:] }
    func heading(_ title:String,_ count:String="")->some View {
        HStack { Text(title.uppercased()).tracking(1.3); Spacer();Text(count) }
            .font(.system(size:10,weight:.bold)).foregroundColor(muted)
    }
    func line(_ left:String,_ right:String,_ color:Color=mint)->some View {
        HStack {Text(left).lineLimit(1);Spacer();Text(right).foregroundColor(color).bold()}
            .font(.system(size:13,weight:.medium)).frame(height:20)
    }
    func note(_ text:String)->some View {
        Text(text).font(.system(size:12)).foregroundColor(muted).lineSpacing(3)
            .fixedSize(horizontal:false,vertical:true).frame(maxWidth:.infinity,alignment:.leading)
    }
    var header:some View {
        VStack(spacing:9) {
            HStack(spacing:5) {
                HStack(spacing:6) {
                Image(nsImage:(model.mode == 3 ? Emblem.battle : .hearth).image(size:21))
                if model.mode==3 {
                    Text(model.bg.isEmpty ? "BG" : game.str("status")=="Choose hero" ? "Choose hero" : "R\(game.num("turn")) · "+game.str("status"))
                        .font(.system(size:13,weight:.bold))
                    Spacer()
                    if game.str("status")=="Combat" {
                        Text((game["win"] as? Int).map { "≈\($0)% win" } ?? "—")
                            .font(.system(size:15,weight:.bold)).foregroundColor(mint)
                            .help("Estimated win chance. Some effects and summons are omitted.")
                    }
                } else {
                Text("DECK LANTERN").tracking(1.2).font(.system(size:11,weight:.bold))
                Spacer()
                Text("\(model.data.num("wins"))W   \(model.data.num("losses"))L").foregroundColor(mint).font(.system(size:12,weight:.bold))
                }
                }.frame(height:22).overlay { if !CommandLine.arguments.contains("--preview") { Handle(drag:drag) } }.help("Drag to move Deck Lantern")
                if !model.fighting {
                Button { action(12) } label: {
                    Image(systemName:model.compact ? "plus" : "minus").frame(width:22,height:22).contentShape(Rectangle())
                }.buttonStyle(.plain).help(model.compact ? "Expand" : "Collapse")
                }
                Button { action(10) } label: {
                    Image(systemName:"xmark").frame(width:22,height:22).contentShape(Rectangle())
                }.buttonStyle(.plain).help("Hide until restored from the menu bar")
            }
            if model.mode != 3 {
            HStack(spacing:3) {
                ForEach(modes.indices,id:\.self) { i in
                    Button { action(i) } label: {
                    Text(modes[i]).font(.system(size:12,weight:.semibold))
                        .frame(maxWidth:.infinity).padding(.vertical,5)
                        .foregroundColor(model.mode==i ? .black : muted)
                        .background(model.mode==i ? mint : Color.clear).cornerRadius(6).contentShape(Rectangle())
                    }.buttonStyle(.plain)
                }
            }.padding(3).background(Color.white.opacity(0.07)).cornerRadius(9)
            }
            if (model.mode < 2 || ((model.suggesting || model.live) && !model.compact)) && !game.isEmpty && !model.inBG {
                HStack {
                    Text(game.str("title")).font(.system(size:18,weight:.bold)).lineLimit(1)
                    Spacer()
                    Text("T\(game.num("turn"))").foregroundColor(gold).bold()
                }
                HStack {
                    Text("vs "+game.str("opponent")).lineLimit(1)
                    Spacer()
                    Text(game.str("status")).foregroundColor(mint)
                    if game.str("result").isEmpty && game.num("started")>0 {
                        Text(Date(timeIntervalSince1970:Double(game.num("started"))),style:.timer)
                            .monospacedDigit().frame(width:44,alignment:.trailing)
                    }
                }.font(.system(size:12,weight:.medium)).foregroundColor(muted)
            }
        }
    }
    @ViewBuilder var ranked:some View {
        let plays=game.rows("events").filter{ ($0[1] as? Bool)==false }
        let cards=game.rows("deck")
        let total=game.num("total")
        let sum=cards.reduce(0){ $0+($1[2] as? Int ?? 0) }
        if model.opponent {
            Button { action(13) } label: { heading("Opponent plays","‹  Deck").contentShape(Rectangle()) }.buttonStyle(.plain)
            if plays.isEmpty { note("No opponent cards revealed yet.") }
            ForEach(Array(plays.suffix(15).reversed().enumerated()),id:\.offset) { _,p in
                line(p[2] as? String ?? "", "T\(p[0])",gold)
            }
        } else {
            let pages=max(1,(cards.count+14)/15)
            let start=min(model.page,pages-1)*15
            heading("Deck · estimate","\(total) left")
            if cards.isEmpty { note(total==0 ? "No cards remaining." : "No matching deck list yet. Queue with a saved deck to enable estimates.") }
            VStack(spacing:2) {
                ForEach(Array(cards.dropFirst(start).prefix(15).enumerated()),id:\.offset) { _,row in
                    let cost=row[0] as? Int ?? -1
                    let count=row[2] as? Int ?? 0
                    HStack(spacing:8) {
                        Text(cost<0 ? "?" : String(cost)).font(.system(size:11,weight:.bold)).frame(width:19,height:19)
                            .background(Color.blue.opacity(0.39)).clipShape(Circle())
                        Text(row[1] as? String ?? "").font(.system(size:12,weight:.medium)).lineLimit(1)
                        Spacer(minLength:2)
                        if total>0 && sum==total {
                            Text(String(format:"%.0f%%",100*Double(count)/Double(total))).font(.system(size:10)).foregroundColor(muted)
                        }
                        Text("×\(count)").font(.system(size:12,weight:.bold)).foregroundColor(mint)
                    }.frame(height:21)
                }
            }
            if pages>1 { Button { action(14) } label: { heading("Page \(start/15+1) of \(pages)","Next page  ›").contentShape(Rectangle()) }.buttonStyle(.plain) }
            if sum != total && !cards.isEmpty { note("Deck changed or incomplete. Draw odds hidden.") }
            Divider()
            Button { action(13) } label: { heading("Last opponent play","History  ›").contentShape(Rectangle()) }.buttonStyle(.plain)
            if let p=plays.last { line(p[2] as? String ?? "","T\(p[0])",gold) }
            else { note("No cards revealed yet.") }
        }
    }
    @ViewBuilder var quests:some View {
        let counts=game["quests"] as? Object ?? [:]
        heading("This match","Observed")
        ForEach(["Cards played","Spells cast","Holy spells","Shadow spells","Black Empire cards","Old God actions","C’Thun support plays"],id:\.self){ key in
            line(key,String(counts.num(key)),counts.num(key)>0 ? mint : muted)
        }
        Divider()
        heading("Quest notes")
        note("These are action counts. Hearthstone confirms actual credit and Ranked bonuses.")
        note("C’Thun support cards are counted separately from direct Old God actions.")
    }
    @ViewBuilder var coach:some View {
        let m=match
        if m.isEmpty { note("Finish a Ranked game to see the recap here.") }
        else {
            let own=m.rows("events").filter{($0[1] as? Bool)==true}
            let spare=m.rows("spare").filter{ ($0[1] as? Int ?? 0)>=2 }
            heading("Ranked review","\(min(model.review+1,model.history.count)) / \(model.history.count)")
            line(m.str("title"),m.str("result"),m.str("result")=="Won" ? mint : gold)
            note("vs \(m.str("opponent"))  ·  \(m.num("turn")) turns  ·  \(m.str("clock"))")
            Divider()
            heading("Review point")
            let picks=(m["opening"] as? Object ?? [:]).rows("picks")
            let replaces=picks.filter{($0[1] as? String)=="Replace"}.compactMap{$0[0] as? String}
            if !replaces.isEmpty {
                note("Opening hand · Consider replacing "+replaces.joined(separator:", ")+". "+(picks.first{($0[1] as? String)=="Replace"}?[2] as? String ?? ""))
            } else if let p=spare.max(by:{($0[1] as? Int ?? 0)<($1[1] as? Int ?? 0)}) {
                note("Turn \(p[0]) ended with about \(p[1]) base mana unused. Was holding a card worth losing that tempo? Check for Overload or a planned combo.")
            } else if (m["quests"] as? Object ?? [:]).num("C’Thun support plays")>0 {
                note("Check the quest counter after this game. Support cards can trigger C’Thun effects without counting as direct activations.")
            } else {
                let first=own.first?[0] as? Int ?? 0
                note(first>2 ? "Your first card came down on turn \(first). Review the opening hand for cheaper options against this matchup." : "Review your last two turns. Compare the damage you spent on trades with the pressure your opponent still had on board.")
            }
            heading("Your last plays","\(own.count) total")
            ForEach(Array(own.suffix(6).enumerated()),id:\.offset) { _,p in
                line(p[2] as? String ?? "","T\(p[0])",muted)
            }
            Divider()
            heading("Recent ranked games")
            ForEach(Array(model.history.prefix(4).enumerated()),id:\.offset) { index,g in
                Button { action(40+index) } label: { line(g.str("clock")+"  vs "+g.str("opponent"),g.str("result"),g.str("result")=="Won" ? mint : gold).contentShape(Rectangle()) }.buttonStyle(.plain)
            }
        }
    }
    @ViewBuilder var openingGuide:some View {
        heading("Opening hand",model.opening.str("profile"))
        ForEach(Array(model.opening.rows("picks").enumerated()),id:\.offset) { index,pick in
            let choice=pick[1] as? String ?? ""
            VStack(alignment:.leading,spacing:4) {
                line("\(index+1). "+(pick[0] as? String ?? ""),choice,choice=="Keep" ? mint : choice=="Replace" ? gold : muted)
                note(pick[2] as? String ?? "")
            }.padding(8).background(Color.white.opacity(0.06)).cornerRadius(8)
        }
        note("Opening suggestions only. Select your replacements in Hearthstone.")
    }
    @ViewBuilder var liveCoach:some View {
        let tip=game["tip"] as? Object ?? [:]
        if game.str("status")=="Your turn" {
            heading("Consider", "≈ \(tip.num("mana")) mana")
            ForEach(Array(tip.rows("steps").enumerated()),id:\.offset) { i,row in
                line("\(i+1). "+(row[0] as? String ?? ""), "\(row[1]) mana")
            }
            note(tip.str("note"))
            Divider()
            heading("In hand",String(tip.rows("hand").count))
            ScrollView {
                VStack {
                    ForEach(Array(tip.rows("hand").enumerated()),id:\.offset) { _,row in
                        line(row[0] as? String ?? "", (row[1] as? Int ?? -1)<0 ? "?" : "\(row[1])",gold)
                    }
                }
            }
        } else {
            note("Waiting for your turn. Suggestions update as your hand and mana change.")
            heading("Recent opponent plays")
            ForEach(Array(game.rows("events").filter{$0[1] as? Bool == false}.suffix(6).reversed().enumerated()),id:\.offset) { _,row in
                line(row[2] as? String ?? "", "T\(row[0])")
            }
        }
    }
    func shopName(_ m:Object) -> some View {
        Text(m.str("name")).font(.system(size:12,weight:.semibold)).foregroundColor(.white)
            .lineLimit(2).minimumScaleFactor(0.85).multilineTextAlignment(.leading)
            .frame(width:106,alignment:.leading)
    }
    @ViewBuilder func shopAdvice(_ advice:Object)->some View {
        if let action=advice["action"] as? String {
            let icon=["level":"star.fill","roll":"arrow.counterclockwise","freeze":"snowflake"]
            let label=["level":"UPGRADE","roll":"REROLL","freeze":"FREEZE"]
            HStack(spacing:9) {
                Image(systemName:icon[action] ?? "star").font(.system(size:21,weight:.heavy))
                    .foregroundColor(gold).shadow(color:.black,radius:1,y:1).frame(width:35,height:39)
                    .background(LinearGradient(colors:[Color.purple,Color(red:0.23,green:0.05,blue:0.36)],startPoint:.top,endPoint:.bottom))
                    .clipShape(RoundedRectangle(cornerRadius:10))
                    .overlay(RoundedRectangle(cornerRadius:10).stroke(gold,lineWidth:1.5))
                VStack(alignment:.leading,spacing:3) {
                    HStack {
                        Text(label[action] ?? "").foregroundColor(mint)
                        Spacer()
                        Text("\(advice.num("price"))g").foregroundColor(gold)
                    }.font(.system(size:12,weight:.bold))
                    Text(advice.str("reason")).font(.system(size:12,weight:.medium)).lineLimit(1).minimumScaleFactor(0.8)
                }
                if let target=advice["target"] as? Object {Portrait(unit:target,size:40)}
            }.frame(height:64)
            Divider()
        } else if let buy=advice["buy"] as? Object {
            HStack(spacing:8) {
                Portrait(unit:buy,size:42,selected:true)
                if !buy.str("kind").isEmpty {
                    VStack(alignment:.leading,spacing:4) {
                        HStack {
                            Text(buy.str("kind")=="spell" ? "BUY SPELL #\(buy.num("pos"))" : "USE POWER").foregroundColor(mint)
                            Spacer()
                            Text("\(buy.num("price"))g").foregroundColor(gold)
                        }
                        Text(advice.str("reason")).foregroundColor(.white).font(.system(size:12,weight:.medium))
                    }.help(buy.str("name")+" · "+buy.str("text"))
                    if let target=advice["target"] as? Object {
                        Image(systemName:"arrow.right").foregroundColor(muted)
                        Portrait(unit:target,size:38)
                    }
                } else {
                VStack(alignment:.leading,spacing:3) {
                    Text("BUY #\(buy.num("pos")) · \(buy.num("price"))g").foregroundColor(mint)
                    shopName(buy)
                }
                Spacer(minLength:0)
                if let sell=advice["sell"] as? Object {
                    Divider().frame(height:32)
                    Portrait(unit:sell,size:42)
                    VStack(alignment:.leading,spacing:3) {
                        Text("SELL #\(sell.num("pos"))").foregroundColor(gold)
                        shopName(sell)
                    }
                } else {
                    Text(advice.str("reason")).foregroundColor(muted).font(.system(size:11,weight:.medium))
                }
                }
            }.font(.system(size:12,weight:.bold)).lineLimit(1).minimumScaleFactor(0.75)
                .frame(height:64)
            Divider()
        }
    }
    func affinity(_ h:Object)->[String] {
        let fit=h["fit"] as? [String:Int] ?? [:]
        return model.tribes.filter{fit[$0] != nil}.sorted()
    }
    var tribeRecords:[String:Object] {
        let stats=model.data["stats"] as? [String:Object]
        return stats?["0"]?["tribes"] as? [String:Object] ?? [:]
    }
    func tribeEffect(_ h:Object)->(String,Double)? {
        let fit=h["fit"] as? [String:Int] ?? [:]
        let effects:[(String,Double)]=affinity(h).compactMap { name in
            guard let adjustment=tribeRecords[name]?["adjustment"] as? NSNumber else {return nil}
            return (name,adjustment.doubleValue * min(1,Double(fit[name] ?? 0)/10))
        }
        // One best available route per hero, without stacking bonuses across tribes.
        return effects.max { $0.1 < $1.1 }
    }
    func score(_ h:Object)->Double {
        let fit=h["fit"] as? [String:Int] ?? [:]
        let bonus=affinity(h).reduce(0){$0+(fit[$1] ?? 0)}
        return Double(h.num("personal")+min(36,bonus)) + (tribeEffect(h)?.1 ?? 0)
    }
    func heroStats(_ h:Object)->String {
        let n=h.num("games")
        if n==0 {return "No past games"}
        let avg=(h["average"] as? NSNumber)?.doubleValue ?? 0
        return String(format:"%.1f avg · %.0f%% top 4 · %d played",avg,100*Double(h.num("top"))/Double(n),n)
    }
    @ViewBuilder var heroPicker:some View {
        let options=model.heroes
        let pick=options.max { a,b in
            if score(a)==score(b) {return a.num("armor")<b.num("armor")}
            return score(a)<score(b)
        } ?? [:]
        let matched=affinity(pick)
        let tie=options.filter{score($0)==score(pick)}.count>1
        Text(model.tribes.isEmpty ? "History + armor" : model.tribes.sorted().joined(separator:" · "))
            .font(.system(size:11,weight:.semibold)).foregroundColor(muted)
            .lineLimit(1).minimumScaleFactor(0.72)
        Divider()
        ForEach(options.indices,id:\.self) { i in
            let h=options[i]
            let best=h.num("pos")==pick.num("pos")
            HStack(spacing:10) {
                Portrait(unit:h,size:47,selected:best)
                VStack(alignment:.leading,spacing:3){
                    Text(h.str("name")).font(.system(size:13,weight:.bold)).lineLimit(1).minimumScaleFactor(0.78)
                    Text(heroStats(h)).font(.system(size:11)).foregroundColor(muted).lineLimit(1).minimumScaleFactor(0.78)
                }
                Spacer(minLength:0)
                if best {Text("PICK").font(.system(size:10,weight:.heavy)).foregroundColor(mint)}
            }.frame(height:53).help(h.str("power")+"\n"+h.str("text"))
        }
        Divider()
        if let (name,delta)=tribeEffect(pick), delta != 0, let row=tribeRecords[name] {
            note("\(name) · Your top 4: \(row.num("top"))/\(row.num("games")) · "+(delta>0 ? "Boosted pick" : "Lower fit"))
        } else if !matched.isEmpty {
            note("Fits "+matched.joined(separator:", ")+". "+pick.str("power"))
        } else if tie {
            note("Similar scores. Armor breaks ties.")
        } else {
            note("Based on your finishes. Small samples count less.")
        }
    }
    @ViewBuilder var battlegrounds:some View {
        let bg=model.bg
        let scout=bg["scout"] as? Object ?? [:]
        let units=scout["portraits"] as? [Object] ?? []
        let mine=bg["order"] as? [Object] ?? []
        if !model.heroes.isEmpty {heroPicker}
        else if bg.str("status")=="Choose hero" {note("Waiting for hero choices…")}
        else if bg.isEmpty || bg.str("status")=="Complete" {
            note("Waiting for the next lobby.")
        } else {
            shopAdvice(bg["shop"] as? Object ?? [:])
            if units.isEmpty {
                note("No prior board seen.")
            } else {
                line(scout.str("hero"),"Last seen R\(scout.num("round"))")
                HStack(spacing:5) {
                    ForEach(units.indices,id:\.self) { i in
                        let m=units[i]
                        Portrait(unit:m)
                    }
                }.frame(maxWidth:.infinity)
            }
            if !mine.isEmpty {
                Divider()
                heading("Suggested →","# = current slot")
                HStack(spacing:5) {
                    ForEach(mine.indices,id:\.self) { i in
                        let m=mine[i]
                        let selected=m.num("pos") != i+1
                        VStack(spacing:4) {
                            Portrait(unit:m,selected:selected)
                            Text("#\(m.num("pos"))").font(.system(size:11,weight:.bold)).foregroundColor(selected ? mint : muted)
                        }
                    }
                }.frame(maxWidth:.infinity)
            }

        }
    }
    var body:some View {
        VStack(alignment:.leading,spacing:10){
            header
            if !model.compact && !model.fighting {
                Divider()
                if model.mode==3 {battlegrounds}
                else if model.suggesting {openingGuide}
                else if model.live {liveCoach}
                else if model.inBG && model.mode<2 {note("Switch to BG for scouting and positioning.")}
                else if model.mode==2 {coach}
                else if game.isEmpty {
                    Text(model.data.str("message")).bold()
                    note("Open the spiral or swords icon in the menu bar to switch views. Drag the title to move the panel.")
                } else if model.mode==1 {quests}
                else {ranked}
            }
            if model.mode != 3 {Spacer(minLength:0)}
            if model.mode != 3 {heading(model.live ? "Local rules" : model.suggesting ? "Opening guide" : model.mode==2 ? "Local review" : game.str("mode"),"Menu bar  ↗")}
        }.padding(15).frame(width:model.width,height:model.height,alignment:.top)
            .foregroundColor(.white).colorScheme(.dark)
            .background(LinearGradient(colors:[Color(red:0.075,green:0.145,blue:0.18),Color(red:0.04,green:0.066,blue:0.1)],startPoint:.topLeading,endPoint:.bottomTrailing).opacity(0.985))
            .clipShape(RoundedRectangle(cornerRadius:17))
            .overlay(RoundedRectangle(cornerRadius:17).stroke(Color.white.opacity(0.17)))
            .scaleEffect(model.scale)
            .frame(width:model.width*model.scale,height:model.height*model.scale)
    }
}

class App: NSObject, NSApplicationDelegate, NSMenuDelegate {
    let model=Model()
    let item=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
    let panel=NSPanel(contentRect:NSRect(x:0,y:0,width:292,height:650),styleMask:[.nonactivatingPanel,.borderless],backing:.buffered,defer:false)
    var process:Process?
    var hidden=false
    var keepOnTop = !prefs.bool(forKey:"normalWindowLevel")
    var menu=NSMenu()
    private lazy var historyWindow:NSWindow = {
        let w=NSWindow(contentRect:NSRect(x:0,y:0,width:644,height:650),
                       styleMask:[.titled,.closable,.resizable,.miniaturizable],backing:.buffered,defer:false)
        w.title="Deck Lantern • Hero & tribe stats"
        w.isReleasedWhenClosed=false
        w.contentView=NSHostingView(rootView:HeroHistory(model:model))
        w.center()
        return w
    }()
    var stopped=false
    var screenIndex=prefs.integer(forKey:"screen")
    func applicationDidFinishLaunching(_ n:Notification) {
        NSApp.setActivationPolicy(.accessory)

        item.button?.toolTip="Deck Lantern • Hearthstone overlay"
        menu.delegate=self
        item.menu=menu
        panel.backgroundColor = .clear
        panel.isOpaque=false
        panel.hasShadow=false
        panel.allowsToolTipsWhenApplicationIsInactive=true
        panel.ignoresMouseEvents=prefs.bool(forKey:"clickThrough")
        panel.hidesOnDeactivate=false
        panel.level = keepOnTop ? .floating : .normal
        panel.collectionBehavior=[.canJoinAllSpaces,.fullScreenAuxiliary,.ignoresCycle]
        panel.isReleasedWhenClosed=false
        model.compact=prefs.bool(forKey:"compact")
        let savedMode=prefs.integer(forKey:"mode")
        model.mode=modes.indices.contains(savedMode) ? savedMode : 0
        let host=PanelHost(rootView:Overlay(action:{ [weak self] in self?.select($0) },
            drag:{ [weak self] in self?.movePanel($0) },model:model))
        host.sizingOptions=[]
        panel.contentView=host
        if CommandLine.arguments.count==4 && CommandLine.arguments[1]=="--preview" {
            preview(CommandLine.arguments[2],CommandLine.arguments[3]); return
        }
        refresh()
        Timer.scheduledTimer(withTimeInterval:1,repeats:true){[weak self] _ in self?.refresh()}
        launch()
        requestLobbyAccess()
    }
    @MainActor func preview(_ json:String,_ folder:String) {
        do {
            model.data=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:json))) as! Object
            model.compact=false
            model.tribes=Set(model.data["previewTribes"] as? [String] ?? [])
            if let unit = (model.bg["order"] as? [Object])?.first {
                let host = NSHostingView(rootView:Portrait(unit:unit).detail)
                host.frame = NSRect(origin:.zero,size:host.fittingSize)
                host.layoutSubtreeIfNeeded()
                if let rep = host.bitmapImageRepForCachingDisplay(in:host.bounds) {
                    host.cacheDisplay(in:host.bounds,to:rep)
                    try rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:folder+"/hover.png"))
                }
            }
            if model.data["stats"] != nil {
                let host=NSHostingView(rootView:HeroHistory(model:model,showTribes:true).frame(width:644,height:650))
                host.frame=NSRect(origin:.zero,size:host.fittingSize)
                host.layoutSubtreeIfNeeded()
                if let rep=host.bitmapImageRepForCachingDisplay(in:host.bounds) {
                    host.cacheDisplay(in:host.bounds,to:rep)
                    try rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:folder+"/stats.png"))
                }
            }
            let icon=Emblem.hearth.image(size:108,template:true)
            let canvas=NSImage(size:NSSize(width:108,height:108))
            canvas.lockFocus()
            NSColor.white.setFill()
            NSRect(x:0,y:0,width:108,height:108).fill()
            icon.draw(in:NSRect(x:0,y:0,width:108,height:108))
            canvas.unlockFocus()
            if let tiff=canvas.tiffRepresentation,let bitmap=NSBitmapImageRep(data:tiff) {
                try bitmap.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:folder+"/lantern.png"))
            }
            for i in modes.indices {
                model.mode=i
                let host=NSHostingView(rootView:Overlay(model:model))
                host.frame=NSRect(origin:.zero,size:host.fittingSize)
                host.layoutSubtreeIfNeeded()
                guard let rep=host.bitmapImageRepForCachingDisplay(in:host.bounds) else {exit(2)}
                host.cacheDisplay(in:host.bounds,to:rep)
                try rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:folder+"/view\(i).png"))
            }
            exit(0)
        } catch {print(error);exit(1)}
    }
    var grabOffset: NSPoint?
    var anchor: NSPoint? = (prefs.array(forKey:"anchor") as? [Double]).flatMap {
        $0.count==2 ? NSPoint(x:$0[0],y:$0[1]) : nil
    }
    func movePanel(_ event:NSEvent) {
        // Track the grab point until mouse-up. A window-server drag can
        // return before the panel has reached its final position.
        if event.type == .leftMouseDown {
            grabOffset = event.locationInWindow
            return
        }
        guard let offset = grabOffset else { return }
        let pointer = panel.convertPoint(toScreen:event.locationInWindow)
        panel.setFrameOrigin(NSPoint(x:pointer.x-offset.x,y:pointer.y-offset.y))
        guard event.type == .leftMouseUp else { return }
        grabOffset = nil
        if let screen=panel.screen, let index=NSScreen.screens.firstIndex(of:screen) {
            screenIndex=index
            prefs.set(index,forKey:"screen")
        }
        let top=NSPoint(x:panel.frame.minX,y:panel.frame.maxY)
        anchor=top
        prefs.set([Double(top.x),Double(top.y)],forKey:"anchor")
        refresh()
    }
    var readingLobby = false
    var lastRead = Date.distantPast
    var draftStart = Date.distantPast
    var previousRead: Set<String>?
    var packProgress:String?
    var autoTribes = prefs.object(forKey:"disableLobbyReader") != nil
        ? !prefs.bool(forKey:"disableLobbyReader") : CGPreflightScreenCaptureAccess()

    @MainActor func draftPID() -> pid_t? {
        guard autoTribes, !hidden, !stopped, model.mode == 3, !model.compact,
              !model.heroes.isEmpty, model.tribes.isEmpty,
              Date().timeIntervalSince(draftStart) < 90,
              let game = NSWorkspace.shared.frontmostApplication,
              game.bundleIdentifier == "unity.Blizzard Entertainment.Hearthstone" else { return nil }
        return game.processIdentifier
    }

    @MainActor func requestLobbyAccess() {
        guard #available(macOS 14.0, *), autoTribes, !prefs.bool(forKey:"askedForLobbyAccess"),
              !CGPreflightScreenCaptureAccess() else { return }
        prefs.set(true,forKey:"askedForLobbyAccess")
        CGRequestScreenCaptureAccess()
    }

    @MainActor func readLobby() {
        guard #available(macOS 14.0, *), !readingLobby,
              let pid = draftPID(), Date().timeIntervalSince(lastRead) > 1.4 else { return }
        lastRead = Date()
        guard CGPreflightScreenCaptureAccess() else { return }
        readingLobby = true
        let start = draftStart
        Task { @MainActor in
            defer { readingLobby = false }
            let eligible = { self.draftStart == start && self.draftPID() == pid }
            let result = try? await LobbyReader.read(pid:pid,eligible:eligible)
            guard eligible() else { return }
            if let tribes = result, previousRead == tribes { model.tribes = tribes }
            previousRead = result
        }
    }

    private var displayedEmblem: Emblem?
    func refresh(){
        let emblem: Emblem = model.mode == 3 ? .battle : .hearth
        if displayedEmblem != emblem {
            item.button?.image = emblem.image(size:18,template:true)
            item.button?.toolTip = "Deck Lantern • " + (model.mode == 3 ? "Battlegrounds" : "Hearthstone")
            displayedEmblem = emblem
        }
        Task { @MainActor in self.readLobby() }
        guard grabOffset == nil else { return }
        let screens=NSScreen.screens
        guard !screens.isEmpty else{return}
        let savedScreen = anchor.flatMap { point in
            screens.first { $0.frame.contains(NSPoint(x:point.x+1,y:point.y-1)) }
        }
        let rect=(savedScreen ?? screens[min(screenIndex,screens.count-1)]).visibleFrame
        let scale=min(1,(rect.height-24)/model.height,(rect.width-24)/model.width)
        if model.scale != scale {model.scale=scale}
        let h=model.height*scale, width=model.width*scale
        var r=NSRect(x:rect.maxX-width-12,y:rect.maxY-h-12,width:width,height:h)
        if let top=anchor {
            r.origin.x=max(rect.minX,min(top.x,rect.maxX-r.width))
            r.origin.y=max(rect.minY,min(top.y-h,rect.maxY-h))
        }
        if panel.frame != r {panel.setFrame(r,display:true)}
        let active=NSWorkspace.shared.frontmostApplication?.bundleURL?.lastPathComponent=="Hearthstone.app"
        let level: NSWindow.Level = keepOnTop || active ? .floating : .normal
        if panel.level != level { panel.level = level }
        let show = !hidden && (keepOnTop || active)
        if show && !panel.isVisible {panel.orderFrontRegardless()}
        if !show && panel.isVisible {panel.orderOut(nil)}
    }
    func menuNeedsUpdate(_ menu:NSMenu) {
        menu.removeAllItems()
        func add(_ title:String,_ id:Int,_ check:Bool=false) {
            let entry=menu.addItem(withTitle:title,action:#selector(choose(_:)),keyEquivalent:"")
            if id == 0 || id == 3 { entry.image = (id == 3 ? Emblem.battle : .hearth).image(size:18) }
            entry.target=self;entry.tag=id;entry.state=check ? .on : .off
        }
        menu.addItem(withTitle:"Deck Lantern  •  \(model.data.str("message").isEmpty ? model.game.str("status") : model.data.str("message"))",action:nil,keyEquivalent:"")
        add(hidden ? "Show overlay" : "Hide overlay",10)
        add("Hero & tribe stats…",22)
        add("Always on top",19,keepOnTop)
        add("Click through to game",15,panel.ignoresMouseEvents)
        if Bundle.main.url(forResource:"portraits",withExtension:"txt") != nil {
            add(packProgress ?? "Download portraits from HearthstoneJSON",21)
        }
        add("Opening hand tips",16,model.showOpening)
        if #available(macOS 14.0, *) { add("Read lobby tribes automatically",18,autoTribes) }
        menu.addItem(.separator())
        for i in modes.indices { add(modes[i],i,model.mode==i) }
        if model.mode==0 {
            add("Opponent history",13,model.opponent)
            if !model.opponent && model.game.rows("deck").count>15 {add("Next deck page",14)}
        }
        if model.mode==2 {
            for (i,g) in model.history.enumerated() {
                add("\(g.str("clock"))   \(g.str("title")) vs \(g.str("opponent"))  ·  \(g.str("result"))",40+i,i==model.review)
            }
        }
        if NSScreen.screens.count>1 {add("Move to next display",25)}
        if stopped { add("Restart log reader",30) }
        menu.addItem(.separator())
        add("Quit Deck Lantern",31)
    }
    @MainActor @objc func choose(_ sender:NSMenuItem) {
        select(sender.tag)
    }
    @MainActor func select(_ i:Int) {
        switch i {
        case 0...3: model.mode=i; model.review=0; model.opponent=false; model.page=0; model.compact=false;hidden=false
        case 10: hidden.toggle()
        case 12: model.compact.toggle()
        case 13: model.opponent.toggle();model.compact=false
        case 14: model.page=(model.page+1)%max(1,(model.game.rows("deck").count+14)/15)
        case 22:
            NSApp.activate(ignoringOtherApps:true)
            historyWindow.makeKeyAndOrderFront(nil)
            return
        case 21:
            guard packProgress == nil else {return}
            packProgress="Preparing portraits…"
            Task { @MainActor in
                await PortraitPack.download { done,total in
                    self.packProgress="Portraits  \(done) / \(total)"
                    self.model.objectWillChange.send()
                }
                self.packProgress=nil
                self.model.objectWillChange.send()
            }
        case 18:
            autoTribes.toggle()
            prefs.set(!autoTribes,forKey:"disableLobbyReader")
            previousRead=nil
            model.tribes.removeAll()
            if autoTribes {
                prefs.removeObject(forKey:"askedForLobbyAccess")
                requestLobbyAccess()
            }
        case 16:
            model.showOpening.toggle()
            prefs.set(!model.showOpening,forKey:"disableOpening")
        case 15:
            panel.ignoresMouseEvents.toggle()
            prefs.set(panel.ignoresMouseEvents,forKey:"clickThrough")
        case 19:
            keepOnTop.toggle()
            if keepOnTop { hidden=false }
            panel.level = keepOnTop ? .floating : .normal
            prefs.set(!keepOnTop,forKey:"normalWindowLevel")
        case 25:
            anchor=nil
            prefs.removeObject(forKey:"anchor")
            screenIndex=(screenIndex+1)%max(1,NSScreen.screens.count)
        case 30: launch()
        case 31: NSApp.terminate(nil); return
        case 40...49: model.review=i-40;model.compact=false
        default: break
        }
        prefs.set(model.mode,forKey:"mode")
        prefs.set(screenIndex,forKey:"screen");prefs.set(model.compact,forKey:"compact")
        refresh()
    }
    func launch() {
        stopped=false
        let worker=Process(),pipe=Pipe()
        #if STANDALONE
        worker.executableURL=Bundle.main.resourceURL!.appendingPathComponent("runtime/bin/python3.14")
        #else
        worker.executableURL=URL(fileURLWithPath:"/usr/bin/python3")
        #endif
        worker.arguments=["-I","-B","-S","-u",Bundle.main.url(forResource:"tracker",withExtension:"py")!.path]
        worker.standardOutput=pipe
        process=worker
        do {try worker.run()} catch {failed();return}
        DispatchQueue.global(qos:.utility).async {
            var buffer=Data()
            while true {
                let block=pipe.fileHandleForReading.availableData
                if block.isEmpty { break }
                buffer.append(block)
                while let end=buffer.firstIndex(of:10){
                    let json=buffer.prefix(upTo:end)
                    buffer.removeSubrange(...end)
                    guard let obj=try? JSONSerialization.jsonObject(with:json) as? Object else{ continue }
                    DispatchQueue.main.async {
                        if self.model.game.str("key") != (obj["match"] as? Object)?.str("key") {self.model.page=0;self.model.review=0}
                        if let next=obj["match"] as? Object, !next.isEmpty, next.str("key") != self.model.game.str("key") || (next.str("mode")=="Battlegrounds") != self.model.inBG {
                            self.model.tribes.removeAll()
                            self.previousRead=nil
                            self.draftStart=Date()
                            self.model.mode=next.str("mode")=="Battlegrounds" ? 3 : 2
                        }
                        self.model.data=obj
                        self.refresh()
                    }
                }
            }
            DispatchQueue.main.async {self.failed()}
        }
    }
    func failed(){
        stopped=true
        model.data=["message":"Log reader stopped. Restart from the menu."]
    }
    func applicationWillTerminate(_ n:Notification){if process?.isRunning==true {process?.terminate()}}
}
let app=NSApplication.shared
if CommandLine.arguments.count == 3 && CommandLine.arguments[1] == "--icons" {
    try Emblem.writeIconSet(CommandLine.arguments[2])
    exit(0)
}
let delegate=App()
app.delegate=delegate
app.run()
