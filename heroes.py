"""Battlegrounds draft metadata, skin aliases and local placement summaries."""
from collections import defaultdict,Counter
from pathlib import Path
import json,re

TRIBES={'BEAST':'Beast','DEMON':'Demon','DRAGON':'Dragon','ELEMENTAL':'Elemental',
        'MECHANICAL':'Mech','MURLOC':'Murloc','NAGA':'Naga','PIRATE':'Pirate',
        'QUILBOAR':'Quilboar','UNDEAD':'Undead','ABERRATION':'Aberration'}

def build(cards):
    db={c['dbfId']:c for c in cards}
    pool=defaultdict(Counter)
    for c in cards:
        if not c.get('isBattlegroundsPoolMinion'):continue
        for t in c.get('races',[]):
            if t not in TRIBES:continue
            counts=pool[TRIBES[t]]
            counts.update(c.get('mechanics',[]))
            text=c.get('text','').lower()
            if 'spell' in text:counts['SPELL_SUPPORT']+=1
            if 'sell' in text or 'gold' in text.split():counts['ECONOMY']+=1
    result={}
    for c in cards:
        if c.get('type')!='HERO' or not (c.get('battlegroundsHero') or c.get('battlegroundsSkinParentId')):continue
        base=db.get(c.get('battlegroundsSkinParentId'),c)
        power=db.get(c.get('heroPowerDbfId') or base.get('heroPowerDbfId'),{})
        text=' '.join(re.sub(r'<[^>]*>|\[x\]','',power.get('text','')).split())
        lower=text.lower()
        fit={}
        for tribe in TRIBES.values():
            if 'tavern spell' in lower and pool[tribe]['SPELL_SUPPORT']>=2:
                fit[tribe]=min(10,2*pool[tribe]['SPELL_SUPPORT'])
            if 'buy' in lower and 'minion' in lower and pool[tribe]['ECONOMY']>=2:
                fit[tribe]=min(8,2*pool[tribe]['ECONOMY'])
            if base['name']=='Jandice Barov' and pool[tribe]['BATTLECRY']>=4:
                fit[tribe]=pool[tribe]['BATTLECRY']
            if re.search(r'\b'+tribe.lower()+r's?\b',lower):fit[tribe]=30
            for mechanic,keywords in [('BATTLECRY',('battlecry','battlecries')),('DEATHRATTLE',('deathrattle','resummon')),('DIVINE_SHIELD',('divine shield',)),('MAGNETIC',('magnetic',))]:
                if any(w in lower for w in keywords) and pool[tribe][mechanic]>=3:
                    fit[tribe]=max(fit.get(tribe,0),min(12,pool[tribe][mechanic]))
        for tribe in {'Deathwing':['Beast','Undead','Mech'],'Greybough':['Beast','Undead','Mech'],
                      'The Lich King':['Beast','Undead'],'Teron Gorefiend':['Beast','Undead'],
                      'Kurtrus Ashfallen':['Elemental','Pirate'],'Vanndar Stormpike':['Quilboar','Elemental'],
                      'Rokara':['Mech','Dragon'],'Artanis':['Pirate','Elemental'],
                      'Trade Prince Gallywix':['Pirate','Elemental'],'Millhouse Manastorm':['Pirate','Elemental'],
                      'Forest Warden Omu':['Pirate','Elemental'],'George the Fallen':['Murloc','Quilboar'],
                      "Al'Akir":['Dragon','Beast']}.get(base['name'],[]):
            fit[tribe]=max(10,fit.get(tribe,0))
        result[c['id']]=dict(name=c['name'],base=base['name'],art=c['id'],fallback=base['id'],
                            text=text,power=power.get('name',''),fit=fit)
    return result

path=Path(__file__).with_name('heroes.json')
catalog=json.loads(path.read_bytes()) if path.exists() else {}
aliases={h['name']:h['base'] for h in catalog.values()}

portraits={h['base']:h['fallback'] for h in catalog.values()}


def finish(game):
    place=game.get('place')
    if game.get('mode')!='Battlegrounds' or game.get('status')!='Complete' or type(place)!=int or not 1<=place<=8:
        return None,None
    name=game.get('baseHero') or game.get('title','')
    if not name or name=='Battlegrounds':return None,None
    return aliases.get(name,name),place


def personal(games,total):
    return round(10*(4.5*games-total)/(games+6))


def draft(board,me,history):
    results=defaultdict(list)
    if not isinstance(history,dict):
        for game in history:
            hero,place=finish(game)
            if hero:results[hero].append(place)
    rows=[]
    for e,u in board.units.items():
        if u.get('CARDTYPE')!='HERO' or u.get('ZONE')!='HAND' or u.get('CONTROLLER')!=me:continue
        pos=int(u.get('ZONE_POSITION',0))
        h=catalog.get(board.ids.get(e))
        if not h or not 1<=pos<=4:continue
        places=results[h['base']]
        stats=history.get(h['base'],{}) if isinstance(history,dict) else {}
        rows.append(dict(h,pos=pos,armor=int(u.get('ARMOR',0)),games=stats.get('games',len(places)),
                         average=stats.get('average',round(sum(places)/len(places),1) if places else 0),
                         top=stats.get('top',sum(p<=4 for p in places)),
                         personal=stats.get('personal',personal(len(places),sum(places)))))
    if len(rows)<2 or len(set(r['pos'] for r in rows))!=len(rows):return []
    return sorted(rows,key=lambda r:r['pos'])
