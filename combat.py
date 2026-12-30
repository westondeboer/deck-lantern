"""Approximate combat from the initial visible boards. No future events are inputs."""
import random,re
from collections import Counter

def estimate(boards,trials=200):
    rng=random.Random(471)
    outcomes=Counter()
    for _ in range(trials):
        teams=[[list(m) for m in side] for side in boards]
        side=rng.randrange(2) if len(teams[0])==len(teams[1]) else int(len(teams[1])>len(teams[0]))
        index=[0,0]
        for _ in range(80):
            a,b=teams[side],teams[1-side]
            if not a or not b:break
            if not any(m[0] for m in a):
                if not any(m[0] for m in b):break
                side=1-side
                continue
            i=index[side]%len(a)
            while not a[i][0]:i=(i+1)%len(a)
            m=a[i]
            index[side]=i+1
            for _ in range(m[4]):
                if not b:break
                j=rng.choice([j for j,x in enumerate(b) if x[2]] or range(len(b)))
                n=b[j]
                for victim,attacker in ((n,m),(m,n)):
                    if attacker[0]<=0:continue
                    if victim[3]: victim[3]=False
                    elif attacker[5]:
                        victim[1]=0
                        if attacker[5]==1:attacker[5]=0
                    else:victim[1]-=attacker[0]
                for team,k,p in ((a,i,side),(b,j,1-side)):
                    if team[k][1]<=0:
                        if team[k][6]:
                            team[k][6]=False
                            team[k][1]=1
                            team[k][3]=False
                        else:
                            team.pop(k)
                            if index[p]>k:index[p]-=1
                if m[1]<=0:break
            side=1-side
        if teams[0] and teams[1] and any(m[0] for team in teams for m in team):return []
        outcomes['W' if teams[0] and not teams[1] else 'L' if teams[1] and not teams[0] else 'T']+=1
    w,l=[round(100*outcomes[k]/trials) for k in ('W','L')]
    return [w,100-w-l,l]

tags=set('ARMOR TECH_LEVEL EXHAUSTED HEROPOWER_ACTIVATIONS_THIS_TURN HIDE_COST HAS_ACTIVATE_POWER HERO_POWER_DISABLED FROZEN 2442 COST HAS_DRAG_TO_BUY CARDTYPE CONTROLLER ZONE ZONE_POSITION ATK HEALTH DAMAGE DIVINE_SHIELD TAUNT WINDFURY MEGA_WINDFURY VENOMOUS POISONOUS REBORN DEATHRATTLE STEALTH ATTACHED SILENCED BACON_RALLY IMMUNE TAG_SCRIPT_DATA_NUM_1 TAG_SCRIPT_DATA_NUM_2'.split())
class Board:
    def __init__(self):
        self.current=None
        self.units={}
        self.ids={}
    def feed(self,s):
        if s.startswith(('FULL_ENTITY','SHOW_ENTITY','CHANGE_ENTITY')):
            m=re.search(r'(?:ID|Entity)=(?:\[.*? id=)?(\d+)',s)
            self.current=m[1] if m else None
            if m and ' CardID=' in s:
                self.ids[self.current]=s.split(' CardID=',1)[1].strip()
            return
        if s.startswith('tag=') and self.current:
            k,_,v=s[4:].partition(' value=')
            if k not in tags:return
            e=self.current
        elif s.startswith('TAG_CHANGE Entity='):
            self.current=None
            who,_,change=s[18:].partition(' tag=')
            k,_,v=change.partition(' value=')
            if k not in tags:return
            if who.isdigit():e=who
            elif ' id=' in who:e=who.split(' id=')[1].split(' ')[0]
            else:return
        else:
            self.current=None
            return
        if k=='CARDTYPE' and v not in ('HERO','MINION','ENCHANTMENT','SPELL','BATTLEGROUND_SPELL','HERO_POWER','GAME_MODE_BUTTON','MOVE_MINION_HOVER_TARGET'):
            self.units.pop(e,None)
            return
        if k=='ZONE' and v in ('GRAVEYARD','REMOVEDFROMGAME'):
            self.units.pop(e,None)
            return
        if e not in self.units and k not in ('CONTROLLER','CARDTYPE','ZONE','ATTACHED'):return
        self.units.setdefault(e,{})[k]=v
    def snapshot(self,me):
        boards=[[],[]]
        special=False
        for u in sorted(self.units.values(),key=lambda m:int(m.get('ZONE_POSITION',0))):
            if u.get('ZONE')!='PLAY' or u.get('CARDTYPE')!='MINION':continue
            def val(k):return int(u.get(k,0))
            if not u.get('CONTROLLER') or not val('HEALTH'):return None
            hp=val('HEALTH')-val('DAMAGE')
            if hp<=0:continue
            special=special or bool(val('DEATHRATTLE') or val('REBORN'))
            boards[int(u['CONTROLLER']!=me)].append((max(0,val('ATK')),hp,val('TAUNT'),val('DIVINE_SHIELD'),
                4 if val('MEGA_WINDFURY') else 2 if val('WINDFURY') else 1,
                2 if val('POISONOUS') else val('VENOMOUS'),val('REBORN')))
        if not all(0<len(side)<=7 for side in boards):return None
        return boards,special
