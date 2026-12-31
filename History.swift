import SwiftUI

struct HeroHistory: View {
    @ObservedObject var model: Model
    @State private var period = "0"
    @State var showTribes = false
    @State private var sort = "Games"

    private var summary:Object {
        (model.data["stats"] as? [String:Object])?[period] ?? [:]
    }
    private var heroes:[Object] {
        let values = summary[showTribes ? "tribes" : "heroes"] as? [String:Object] ?? [:]
        func score(_ h:Object) -> Double {
            let n = Double(max(1,h.num("games")))
            switch sort {
            case "Average": return -Double(h.num("total"))/n
            case "Top 4": return Double(h.num("top"))/n
            default: return n
            }
        }
        return values.values.sorted {
            if score($0) != score($1) {return score($0) > score($1)}
            return $0.str("name") < $1.str("name")
        }
    }
    func rate(_ top:Int,_ count:Int)->String {
        count == 0 ? "—" : String(format:"%.0f%%",100*Double(top)/Double(count))
    }
    func average(_ total:Int,_ count:Int)->String {
        count == 0 ? "—" : String(format:"%.2f",Double(total)/Double(count))
    }
    func metric(_ title:String,_ value:String)->some View {
        VStack(alignment:.leading,spacing:4) {
            Text(title).font(.caption.bold()).foregroundColor(muted)
            Text(value).font(.title2.bold()).monospacedDigit()
        }.frame(maxWidth:.infinity,alignment:.leading)
    }
    var body:some View {
        let rows = heroes
        let games = rows.reduce(0){$0+$1.num("games")}
        VStack(alignment:.leading,spacing:16) {
            HStack {
                Image(nsImage:Emblem.battle.image(size:32))
                Text("Battlegrounds").font(.title2.bold())
                Spacer()
                Picker("Period",selection:$period) {
                    Text("30 days").tag("30")
                    Text("90 days").tag("90")
                    Text("Lifetime").tag("0")
                }.labelsHidden().pickerStyle(.segmented).frame(width:260)
            }
            HStack {
                metric("Games placed",String(games))
                metric("Avg. place",average(rows.reduce(0){$0+$1.num("total")},games))
                metric("Top 4",rate(rows.reduce(0){$0+$1.num("top")},games))
                metric("Firsts",String(rows.reduce(0){$0+$1.num("first")}))
            }.padding(14).background(mint.opacity(0.09)).cornerRadius(12)
            HStack {
                Picker("Group",selection:$showTribes) {
                    Text("Heroes").tag(false)
                    Text("Tribes").tag(true)
                }.labelsHidden().pickerStyle(.segmented).frame(width:188)
                Spacer()
                Picker("Sort by",selection:$sort) {
                    ForEach(["Games","Average","Top 4"],id:\.self){Text($0)}
                }.frame(width:156)
            }
            HStack {
                Text(showTribes ? "Tribe" : "Hero").frame(maxWidth:.infinity,alignment:.leading)
                Text("Games").frame(width:52)
                Text("Average").frame(width:68)
                Text("Top 4").frame(width:126)
                Text("Firsts").frame(width:50)
            }.font(.caption.bold()).foregroundColor(muted)
            ScrollView {
                LazyVStack(spacing:8) {
                    if rows.isEmpty {Text(showTribes ? "No recorded boards for this period." : "No completed hero placements for this period.").padding()}
                    ForEach(rows.indices,id:\.self) { index in
                        let hero=rows[index]
                        let n=hero.num("games")
                        HStack {
                            if showTribes {
                                Image(systemName:hero["eligible"] == nil ? "circle.dotted" : "checkmark.circle.fill")
                                    .foregroundColor(hero["eligible"] == nil ? muted : mint).frame(width:30,height:30)
                            } else if let path = Bundle.main.url(forResource:hero.str("art"),withExtension:"jpg",subdirectory:"art") ?? PortraitPack.cached(hero.str("art")),
                               let image = NSImage(contentsOf:path) {
                                Image(nsImage:image).resizable().scaledToFill().frame(width:30,height:30).clipShape(Circle())
                            } else {
                                Text(String(hero.str("name").prefix(2))).frame(width:30,height:30).background(muted.opacity(0.2)).clipShape(Circle())
                            }
                            Text(hero.str("name")).bold().lineLimit(1).minimumScaleFactor(0.76).frame(maxWidth:.infinity,alignment:.leading)
                            Text(String(n)).frame(width:52)
                            Text(average(hero.num("total"),n)).frame(width:68).foregroundColor(gold)
                            Text("\(hero.num("top"))/\(n)  ·  "+rate(hero.num("top"),n)).frame(width:126).foregroundColor(mint)
                            Text(String(hero.num("first"))).frame(width:50)
                        }.monospacedDigit()
                        Divider()
                    }
                }
            }
            if showTribes {
                Text("A check marks tribes used for hero picks (3+ lifetime games). Mixed boards stay separate.")
                    .font(.caption).foregroundColor(muted).fixedSize(horizontal:false,vertical:true)
            }
            Text("\(summary.num("matches")) saved matches   ·   \(summary.num("bg")) Battlegrounds   ·   \(summary.num("matches")-summary.num("bg")) Ranked")
                .foregroundColor(muted).font(.caption)
        }.padding(20).frame(minWidth:588,minHeight:440)
            .background(Color(red:0.05,green:0.10,blue:0.14)).foregroundColor(.white).colorScheme(.dark)
    }
}
