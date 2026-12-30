"""Opening-hand reference rules. Input is the user's original offer only."""
from collections import Counter

def guide(hand, deck, card):
    names = [card(k)[1] for k in hand]
    pool = {card(k)[1] for k in deck} | set(names)
    pirate = 'Toy Boat' in pool and ('Southsea Deckhand' in pool or 'Patches the Pirate' in pool)
    package = "Ancestor's Call" in pool and "N'Zoth, Dream's End" in pool
    early = {'Southsea Deckhand','Jolly Roger','Filletfighter','Buccaneer','Bloodsail Flybooter','Treasure Distributor'}
    opener = bool(early.intersection(names))
    seen = Counter()
    def advice(k):
        _,name,cost,_,kind,_ = card(k)
        seen[name]+=1
        if "Sorcerer's Gambit" in pool:
            if name=="Sorcerer's Gambit": return 'Keep','Start your Questline before casting other spells.'
            if name in ('First Flame','Ray of Frost','Magic Trick','Discovery of Magic') and seen[name]==1:
                return 'Keep','Cheap spell for your Questline. Look for different schools.'
        if name=='Patches the Pirate':
            return 'Replace','A Pirate can summon him from your deck.'
        if pirate:
            if name in early:
                return 'Keep','Your cheap Pirate starts the board and can pull Patches.' if 'Patches the Pirate' in pool else 'A one-mana Pirate starts your board.'
            if name in ('Toy Boat',"Ship's Cannon"):
                if seen[name]>1: return 'Replace','One is enough. Look for a cheap Pirate.'
                if not opener: return 'Replace','Find a one-mana Pirate first.'
                return 'Keep','Summon Pirates after it to draw cards.' if name=='Toy Boat' else 'Play before a Pirate for extra damage.'
            if name=='Parachute Brigand':
                return ('Keep','Comes out free when you play a Pirate.') if opener else ('Replace','Look for a Pirate you can play on turn one.')
            if name=='Dig for Treasure': return 'Keep','Find a minion and possibly a Coin.'
            if name=='Swordfish' and opener and seen[name]==1: return 'Keep','Follow your early Pirates with a weapon.'
            if name in ('Cold Blood','Secret Passage','Dread Corsair','Sailboat Captain','Swordfish'):
                return 'Replace','Prioritize cheap Pirates. This pays off later.'
        if package and name in ("N'Zoth, Dream's End","Ancestor's Call",'Eureka!','Prescience'):
            if name=='Prescience' and "N'Zoth, Dream's End" in names:
                return 'Replace','You already have the minion you need.'
            return 'Keep','Part of your early N’Zoth summon plan.'
        if seen[name]>1 and cost>=2: return 'Replace','Look for a different early option.'
        if name in ('Tracking','Resizing Pouch','Scalding Geyser','Illuminate','Trinket Tracker','Ancestral Knowledge','Far Sight'):
            return 'Keep','Helps find your next play.'
        if cost>=4: return 'Replace','Usually too slow for the opening turns.'
        if kind=='MINION' and 0<cost<=2: return 'Keep','Can contest the board early.'
        return 'Flexible','Keep only if it fits your first two turns.'
    return dict(profile='Quest Mage' if "Sorcerer's Gambit" in pool else 'Pirate Rogue'  if pirate else 'N’Zoth Shaman' if package else 'General curve',
                picks=[[card(k)[1],*advice(k)] for k in hand])
