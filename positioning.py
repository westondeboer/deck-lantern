"""Order the current lineup using visible mechanics and the last encounter."""
import json,re
from itertools import permutations
from collections import defaultdict,Counter
from pathlib import Path

data=Path(__file__).with_name('minions.json')
details=json.loads(data.read_bytes()) if data.exists() else {}

def enchantments(board,card):
    # Only interpret paired counters for enchantments with a plain stat template.
    attached=defaultdict(Counter)
    for e,u in board.units.items():
        if u.get('CARDTYPE')!='ENCHANTMENT' or u.get('ZONE')!='PLAY' or not u.get('ATTACHED'):continue
        key=board.ids.get(e,'')
        if not key:continue
        name=card(key)[1]
        text=details.get(key,['',''])[1]
        if re.fullmatch(r'\+0/\+0\.?',text):
            a,h=(u.get('TAG_SCRIPT_DATA_NUM_'+str(i),'') for i in (1,2))
            text=f'+{a}/+{h}' if a.isdigit() and h.isdigit() else ''
        elif not re.fullmatch(r'\+\d+/\+\d+\.?',text):
            # Other counters can mean duration, charges or effect IDs.
            text=''
        if name and name!=key:attached[u['ATTACHED']][(name+' '+text).strip()]+=1
    return attached

def lineup(board,me,card,own,prices=None):
    attached=enchantments(board,card)
    result=[]
    for e,u in board.units.items():
        controller=u.get('CONTROLLER')
        if not controller or (controller==me)!=own or u.get('ZONE')!='PLAY' or u.get('CARDTYPE')!='MINION':continue
        pos=int(u.get('ZONE_POSITION',0))
        hp=int(u.get('HEALTH',0))-int(u.get('DAMAGE',0))
        if not 1<=pos<=7 or hp<=0:continue
        key=board.ids.get(e,'')
        if prices is not None and (e not in prices or u.get('HAS_DRAG_TO_BUY')=='0'):continue
        meta=details.get(key,[key,''])
        art,text=meta[:2]
        # Script counters are card-specific. Jungle King stores its current
        # Beast bonus separately from its own Attack and Health.
        if art=='BG34_PreMadeChamp_004':
            a,h=(u.get('TAG_SCRIPT_DATA_NUM_'+str(i),'') for i in (1,2))
            if a.isdigit() and h.isdigit() and int(a)>0 and int(h)>0:
                text=re.sub(r'\+\d+/\+\d+',f'+{a}/+{h}',text,count=1)
            else:
                text='Base effect · '+text
        flags=[label for k,label in [('SILENCED','Silenced'),('IMMUNE','Immune'),('BACON_RALLY','Rally'),('MEGA_WINDFURY','Mega-Windfury'),('STEALTH','Stealth'),('TAUNT','Taunt'),('DIVINE_SHIELD','Shield'),('REBORN','Reborn'),('VENOMOUS','Venomous'),('POISONOUS','Poisonous'),('WINDFURY','Windfury'),('DEATHRATTLE','Deathrattle')] if int(u.get(k,0))]
        if 'Silenced' in flags:text=''
        elif art!='BG34_PreMadeChamp_004' and any(int(u.get('TAG_SCRIPT_DATA_NUM_'+str(i),0)) for i in (1,2)):
            text='Base effect · '+text if text else ''
        buffs=[f'{label} ×{n}' if n>1 else label for label,n in attached[e].items()]
        result.append(dict(pos=pos,tribes=meta[2] if len(meta)>2 else [],price=prices[e] if prices is not None else None,buffs=buffs,name=card(key)[1] or 'Unknown',atk=int(u.get('ATK',0)),hp=hp,art=art,text=text,flags=flags,golden=art!=key))
    if len({m['pos'] for m in result})!=len(result):return []
    return sorted(result,key=lambda m:m['pos'])

def suggested_order(mine,theirs):
    """Score legal permutations by combat heuristics, never as win probabilities."""
    n=len(mine)
    if n<2:return mine
    def splash(m):
        return any(t in m['text'].lower() for t in ('also damages the enemies next','adjacent enemy','target and an adjacent','adjacent minion and the target'))
    def lethal(m):
        return bool({'Venomous','Poisonous'}.intersection(m['flags']))
    def active(m):
        return m['atk']>0 and "can't attack" not in m['text'].lower()
    def engine(m):
        return m.get('art')=='BG34_PreMadeChamp_004' and 'Silenced' not in m['flags']
    def trigger(m):
        return 'left-most deathrattle' in m['text'].lower()
    targets=[m for m in theirs if not {'Stealth','Immune'}.intersection(m['flags'])]
    targets=[m for m in targets if 'Taunt' in m['flags']] or targets
    threat=max((m['atk'] for m in theirs),default=0)
    cleave=any(map(splash,theirs))
    fixed=set()
    for i,m in enumerate(mine):
        if not splash(m) and not trigger(m) and any(t in m['text'].lower() for t in ('adjacent','neighbor','to the left','to the right','left-most','right-most')):
            fixed.update((i-1,i,i+1))
    slots=[i for i in range(n) if i not in fixed]
    if len(slots)<2:return mine

    # Use final logged stats. Attached stat bonuses are already included.
    def early(m):
        text=m['text'].lower()
        f=m['flags']
        if engine(m):return -100
        if not active(m):return -80
        if 'rally:' in text or 'Rally' in f or 'whenever this attacks' in text:return 90
        if splash(m) and (not theirs or len(theirs)>=3):return 85
        if any(t in text for t in ('whenever a friendly','after a friendly','your other minions have','after you summon')):return -50
        if 'Deathrattle' in f and 'give' in text:return 65
        if 'Deathrattle' in f and 'summon' in text and n==7:return -12
        score=30*m['atk']/(m['atk']+12)
        if 'Shield' in f:score+=14
        if 'Reborn' in f:score+=5
        if 'Windfury' in f or 'Mega-Windfury' in f:score+=16
        if lethal(m) and any(x['hp']>m['atk'] for x in targets):score+=15
        if m['hp']<=threat and not {'Shield','Stealth'}.intersection(f):score+=5
        return score
    opener=None
    options=[i for i in slots if active(mine[i]) and not engine(mine[i])]
    if targets and options and all('Shield' in m['flags'] for m in targets):
        opener=min(options,key=lambda i:(lethal(mine[i]),mine[i]['atk']))
    elif len(targets)==1 and 'Taunt' in targets[0]['flags']:
        enemy=targets[0]
        answers=[i for i in options if lethal(mine[i]) or mine[i]['atk']>=enemy['hp']]
        if answers:
            opener=min(answers,key=lambda i:('Shield' not in mine[i]['flags'] and
                (mine[i]['hp']<=enemy['atk'] or lethal(enemy)),lethal(mine[i]),mine[i]['atk']))
    priority=list(map(early,mine))
    weights=[[priority[i]*(n-j)+(1200 if j==0 and i==opener else 0)
              +((1700 if j==n-1 else 1500) if cleave and j in (0,n-1) and 'Taunt' in m['flags'] and 'Stealth' not in m['flags'] else 0)
              for i,m in enumerate(mine)] for j in range(n)]
    # Macaw triggers the leftmost Deathrattle. Prefer combat buffs over shop rewards.
    dr={i for i,m in enumerate(mine) if 'Deathrattle' in m['flags'] and not trigger(m)}
    utility={i:500 if 'give' in mine[i]['text'].lower() else 250 if n<7 and 'summon' in mine[i]['text'].lower() else 0 for i in dr}
    macaw=any(map(trigger,mine)) and len(dr)>1
    best=None
    indices=list(range(n))
    answer=indices.copy()
    for perm in permutations(slots):
        for j,i in zip(slots,perm):indices[j]=i
        score=sum(row[i] for row,i in zip(weights,indices))
        if macaw:score+=utility[next(i for i in indices if i in dr)]
        if best is None or score>best:
            best=score
            answer=indices.copy()
    return [mine[i] for i in answer]
