"""Local combination reminders. No input automation or hidden information."""
def turn_tip(game,card):
    mana=max(0,game.mana+game.temp-game.spent-game.locked)
    hand=[]
    board=[]
    for e,key in game.cards.items():
        if game.owners.get(e)!=game.me: continue
        data=card(key)
        if game.zones.get(e)=='HAND':
            hand.append([data[1],game.costs.get(e,data[2]),data[4]])
        elif game.zones.get(e)=='PLAY': board.append(data)
    slots=7-sum(c[4] in ('MINION','LOCATION') for c in board)
    weapon=any(c[4]=='WEAPON' for c in board)
    have={c[1] for c in board}
    costs={name:cost for name,cost,kind in hand if cost>=0}
    def fits(*names):
        return all(n in costs for n in names) and sum(costs[n] for n in names)<=mana
    def plan(note,*names):
        return dict(mana=mana,steps=[[n,costs[n]] for n in names],note=note,hand=[[n,v] for n,v,k in hand])
    if fits("Sorcerer's Gambit"):
        return plan("Start the Questline first. Then alternate Fire, Frost and Arcane spells.", "Sorcerer's Gambit")
    if fits("Arcanist Dawngrasp") and slots>0:
        return plan("Play your Questline reward before spending damage spells.", "Arcanist Dawngrasp")
    if fits("Magic Trick") and len(hand)<10:
        return plan("Choose a spell from a school you still need. Check the Questline before casting.", "Magic Trick") if any(card(k)[1]=="Sorcerer's Gambit" for k in game.deck) else plan("Choose a cheap spell you can use this turn.","Magic Trick")
    pirates=['Jolly Roger','Filletfighter','Bloodsail Flybooter','Buccaneer','Southsea Deckhand','Sky Pirate','Treasure Distributor','Dread Corsair']
    if slots>=2:
        for engine,benefit in [("Ship's Cannon","deal 2 damage to a random enemy"),('Toy Boat','draw a card'),('Treasure Distributor','give the new Pirate +1 Attack')]:
            for pirate in pirates:
                if pirate!=engine and fits(engine,pirate):
                    return plan('Play the engine first. Each following Pirate summon can '+benefit+'.',engine,pirate)
    if slots>0:
        if weapon and fits('Southsea Deckhand','Cold Blood'):
            return plan('Deckhand gets Charge with a weapon. Play it first to activate Combo, then buff it before attacking.','Southsea Deckhand','Cold Blood')
        if fits('Buccaneer','Swordfish'):
            return plan('Buccaneer boosts the weapon when you equip it. Dredge a Pirate for the extra Attack.','Buccaneer','Swordfish')
        if not weapon and fits('Swordfish','Southsea Deckhand'):
            return plan('Equip the weapon first to give Deckhand Charge.','Swordfish','Southsea Deckhand')
        if fits('Jolly Roger') and (weapon or 'Dagger Mastery' in have):
            return plan('Play before your hero attacks. If you need a weapon, reserve 2 mana for Dagger Mastery. Leave a slot for the extra Pirate.','Jolly Roger')
        if weapon and fits('Southsea Deckhand'):
            return plan('Attack with Deckhand before spending the last durability on your weapon.','Southsea Deckhand')
        if fits('Dread Corsair') and costs['Dread Corsair']==0:
            return plan('Use the weapon discount before your weapon breaks.','Dread Corsair')
        if "N'Zoth, Dream's End" in costs:
            for n in ('Eureka!',"Ancestor's Call"):
                if fits(n) and sum(k=='MINION' for _,_,k in hand)==1:
                    return plan("N’Zoth is your only minion in hand. "+("This summons a copy." if n=='Eureka!' else "Your opponent can also get a minion."),n)
    for n,reason in [('Watch Over','Choose effects based on the board. Check whether you need healing or Taunts.'),('Tracking','Leave mana for the card you discover.'),('Dig for Treasure','Draw before committing the rest of your mana. A Pirate also gives you a Coin.'),('Scalding Geyser','If you have a good target, Dredge before your next draw.'),('Far Sight','Draw first so you can plan around the discount.')]:
        if fits(n) and len(hand)<10:return plan(reason,n)
    if slots>0:
        for n in pirates:
            if fits(n):return plan('Develop a Pirate. Leave room for extra summons from your deck or hand.',n)
    if mana>=2 and len(hand)<=2 and fits('Secret Passage'):
        return plan('Your hand is nearly empty. Leave mana to use the temporary cards.','Secret Passage')
    choices=[(v,n) for n,v,k in hand if k=='MINION' and 0<=v<=mana and slots>0 and n not in ("Faceless Manipulator","Patches the Pirate")]
    if choices:
        _,n=max(choices)
        return plan('Curve option only. Check Battlecry targets and whether you need to clear the board first.',n)
    return plan('Check remaining attacks and any zero-cost options.' if mana==0 else 'No matching combo. Check trades, Hero Power and any playable spells.')
