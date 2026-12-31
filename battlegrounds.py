"""Battlegrounds recruit actions and visible combat attacks, separated from Ranked."""
import re
import shop,heroes
from positioning import lineup,suggested_order
from combat import Board,estimate
from collections import Counter

class Tavern:
    def __init__(self,card):
        self.card=card
        self.nextID=''
        self.seen={}
        self.playback=0
        self.retry=False
        self.heroIDs={}
        self.board=Board()
        self.fights=[]
        self.lastWarband=[]
        self.actions=[]
        self.attacks=[]
        self.tier=1
        self.hero=''
        self.heroID=''
        self.baseHero=''
        self.choosing=False
        self.place=0
        self.round=0
        self.phase='Choose hero'
        self.start=''
    def capture(self,g):
        if g.me:
            own=lineup(self.board,g.me,self.card,True)
            if own:
                self.lastWarband=[u['tribes'] for u in own]
        initial=self.board.snapshot(g.me)
        portraits=lineup(self.board,g.me,self.card,False)
        rows=[[m['pos'],m['name'],m['atk'],m['hp']] for m in portraits]
        opponent=self.nextID
        scout=dict(round=self.round,units=rows,portraits=portraits,hero=self.heroIDs.get(opponent,'Opponent'))
        if opponent and rows:self.seen[opponent]=scout
        odds=estimate(initial[0]) if initial else []
        sizes=[len(team) for team in initial[0]] if initial else []
        self.fights.append(dict(scout=scout,round=self.round,odds=odds,sizes=sizes,special=bool(initial and initial[1]),outcome=''))

    def feed(self,g,t,s):
        self.board.feed(s)
        if self.phase=='Combat' and s=='TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START':
            self.capture(g)
            self.retry=not self.fights[-1]['sizes']
        if self.retry and s.startswith('BLOCK_START BlockType=ATTACK '):
            self.retry=False
            self.fights.pop()
            self.capture(g)
        if self.phase=='Combat' and s=='TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_END' and self.fights and not self.fights[-1]['outcome']:
            self.fights[-1]['outcome']='Tie'
        if s.startswith('TAG_CHANGE Entity='):
            if ' tag=STATE value=COMPLETE' in s and 'Entity=GameEntity ' in s:
                g.finished=True
                return
            if ' tag=MULLIGAN_STATE ' in s:
                who,val=s[18:].split(' tag=MULLIGAN_STATE value=',1)
                if g.me and (g.names.get(who)==g.me or g.players.get(who)==g.me):
                    self.choosing=val=='INPUT'
                return
            if ' tag=NEXT_OPPONENT_PLAYER_ID ' in s:
                who,val=s[18:].split(' tag=NEXT_OPPONENT_PLAYER_ID value=',1)
                if g.me and (g.names.get(who)==g.me or g.players.get(who)==g.me or (' player='+g.me+']') in who):
                    self.nextID=val if val.isdigit() and val!='0' else ''
                return
            if ' tag=PLAYER_ID value=' in s:
                who,val=s[18:].split(' tag=PLAYER_ID value=',1)
                key=self.board.ids.get(who,'')
                if key and self.card(key)[4]=='HERO':self.heroIDs[val]=self.card(key)[1]
                return
            if not any(key in s for key in (' tag=TURN ',' tag=PLAYER_TECH_LEVEL ',' tag=HERO_ENTITY ',' tag=PLAYER_LEADERBOARD_PLACE ',' tag=PLAYSTATE ',' tag=RESOURCES ',' tag=RESOURCES_USED ')):return
            raw,_,tag=s[18:].partition(' tag=')
            key,_,val=tag.partition(' value=')
            if raw=='GameEntity' and key=='TURN':
                self.retry=False
                g.turn=int(val)
                self.round=(g.turn+1)//2
                self.phase='Recruit' if g.turn%2 else 'Combat'
                self.start=t
            if self.heroID and (' id='+self.heroID+' ') in raw and key=='PLAYER_LEADERBOARD_PLACE':
                self.hero=raw.split('entityName=')[-1].split(' id=')[0].strip()
                self.place=int(val)
                self.baseHero=heroes.aliases.get(self.hero,self.hero)
            if not g.me or (g.names.get(raw) or g.players.get(raw))!=g.me:return
            if key=='HERO_ENTITY': self.heroID=val
            if key=='PLAYER_TECH_LEVEL':self.tier=int(val)
            if key=='RESOURCES':g.mana=int(val)
            if key=='RESOURCES_USED':g.spent=int(val)
            if key=='PLAYSTATE' and val in ('WON','LOST','TIED'):g.result=val.title()
        elif s.startswith(('BLOCK_START BlockType=PLAY ','BLOCK_START BlockType=ATTACK ')):
            actor,_,target=s.partition(' Target=')
            m=re.search(r'entityName=(.*?) id=\d+ zone=(\w+) zonePos=\d+ cardId=(\S+) player=(\d+)\]',actor)
            if not m or not g.me:return
            name,zone,k,pid=m.groups()
            dest=re.search(r'entityName=(.*?) id=',target)
            who=dest[1].strip() if dest and 'UNKNOWN ENTITY' not in dest[1] else ''
            if 'BlockType=ATTACK ' in actor:
                if self.fights and 'zonePos=0 ' in actor and '_HERO_' in k:
                    self.fights[-1]['outcome']='Win' if pid==g.me else 'Loss'
                self.attacks.append([self.round,pid==g.me,name.strip(),who])
                return
            if pid!=g.me:return
            kind='Use'
            if 'DragBuy' in k: kind,name='Buy',who or 'Shop item'
            elif 'DragSell' in k: kind,name='Sell',who or 'Minion'
            elif 'Reroll' in k: kind,name='Roll','Refresh'
            elif 'LockAll' in k: kind='Freeze'
            elif 'TechUp' in k: kind='Tier'
            elif zone=='HAND': kind='Play'
            self.actions.append([self.round,kind,name.strip()])
    def snapshot(self,g,history=()):
        recent=[a for a in self.actions if a[0]==self.round]
        counts=Counter(a[1] for a in self.actions)
        rolls=sum(a[1]=='Roll' for a in recent)
        gold=max(0,g.mana-g.spent)
        if g.finished or g.result:
            note='Review your upgrade rounds and refreshes before the next lobby.'
        elif self.phase=='Combat':
            note='Check which minion attacked first and which effects were lost before triggering.'
        elif rolls>=3:
            note='Before refreshing again, name the upgrade you want. Compare it with the best available purchase.'
        elif gold in (1,2):
            note='Check affordable Tavern spells before spending the rest on refreshes.'
        else:
            note='Compare this round’s shop with the cost of upgrading. Freeze only if there is a purchase worth saving.'
        # GameState can run an entire fight ahead of the animations.
        turn=self.playback or g.turn
        playing=turn>0 and turn%2==0 and (not g.finished or self.playback>0)
        current=(turn+1)//2
        fight=next((f for f in reversed(self.fights) if f['round']==current),{}) if playing else {}
        scout=fight.get('scout',{}) if playing else self.seen.get(self.nextID,{})
        if not playing and (g.finished or g.result or scout.get('round',0)>=current):scout={}
        odds=fight.get('odds',[])
        if playing:note='Simplified estimate. Summons, hero powers and card triggers can change the result.'
        recruiting=not playing and self.phase=='Recruit' and not g.finished and not g.result and current==self.round
        mine=lineup(self.board,g.me,self.card,True) if recruiting else []
        advice={}
        if recruiting:
            previous=self.fights[-1]['outcome'] if self.fights and self.fights[-1]['round']==current-1 else ''
            advice=shop.recommend(self.board,g.me,self.card,mine,gold,current,self.tier,previous)
        order=suggested_order(mine,scout.get('portraits',[]))
        choices=heroes.draft(self.board,g.me,history) if self.choosing and not g.turn and not g.finished else []
        return dict(lastWarband=self.lastWarband,choices=choices,baseHero=self.baseHero,shop=advice,mine=mine,order=order,scout=scout,win=odds[0] if odds else None,fights=self.fights,key=g.key,mode='Battlegrounds',title=self.hero or 'Battlegrounds',status='Combat' if playing else 'Complete' if g.finished or g.result else self.phase,
                    turn=current,tier=self.tier,place=self.place,counts=dict(counts),actions=self.actions,attacks=self.attacks,
                    result=g.result,clock=g.stamp[:5],gold=gold,note=note)
