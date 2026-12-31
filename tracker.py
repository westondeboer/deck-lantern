"""Incremental Hearthstone text-log reader. Emits only public plays and local deck data."""
import base64, json, os, re, sys, time
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from archive import Archive
from opening import guide
from coach import turn_tip
from battlegrounds import Tavern
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parent
LOGS = Path('/Applications/Hearthstone/Logs')
CACHE = Path.home() / 'Library/Preferences/Blizzard/Hearthstone/Cache/Offline'
DATA = Path.home() / 'Library/Application Support/Deck Lantern'
catalog = json.loads((ROOT/'catalog.json').read_bytes())
by_id = {str(v[0]):k for k,v in catalog.items()}

def card(key):
    return catalog.get(key, [0,key,-1,'','',''])

def decode(code):
    stream = iter(base64.b64decode(code,validate=True))
    def read():
        n=0
        for shift in range(0,35,7):
            b=next(stream)
            n |= (b&127)<<shift
            if b<128: return n
        raise ValueError()
    if (read(),read()) != (0,1): raise ValueError()
    read()
    hero = [read() for _ in range(read())][0]
    deck = Counter()
    for count in (1,2,None):
        for _ in range(read()):
            dbf = str(read())
            deck[by_id.get(dbf,'#'+dbf)] += count or read()
    return card(by_id.get(str(hero),''))[3],deck

def seconds(t):
    h,m,s=map(int,t[:8].split(':'))
    return h*3600+m*60+s

def select_deck(path,stamp,hero,seen):
    try: raw=path.read_text(errors='replace')
    except OSError: return '',Counter()
    entries={}
    selected=None
    finding=False
    name='Custom deck'
    for line in raw.splitlines():
        if len(line)<21 or not re.match(r'^. [0-9]{2}:[0-9]{2}:[0-9]{2}',line): continue
        msg=line[19:].strip()
        delta=(seconds(stamp)-seconds(line[2:10]))%86400 if line[2:4].isdigit() else 99999
        if delta>43200: continue
        if msg.endswith(':'): finding=msg.startswith('Finding Game With Deck')
        if msg.startswith('### '): name=msg[4:]
        if msg.startswith('AA'):
            try: cls,deck=decode(msg)
            except (ValueError,StopIteration,IndexError): continue
            if cls==hero:
                entries[msg]=(name,deck)
                if finding and delta<360: selected=(name,deck)
            finding=False
    if selected: return selected
    possible=[pair for pair in entries.values() if not (seen-pair[1])]
    return possible[0] if len(possible)==1 else ('',Counter())

def entity_id(s):
    match=re.search(r'\bid=(\d+)',s)
    return match[1] if match else s

def label(s):
    return {'DEMONHUNTER':'Demon Hunter','DEATHKNIGHT':'Death Knight'}.get(s,s.title())

class Game:
    def __init__(self,folder,stamp):
        self.bg=None
        self.folder,self.stamp=folder,stamp
        self.key=folder.name+'-'+stamp
        self.accounts={p.stem.split('_')[2] for p in CACHE.glob('offlineData_*_*_*.cache')}
        self.pending={}; self.players={}; self.names={}; self.me=''; self.turn=0; self.active=''
        self.mode=''; self.format=''; self.result=''; self.finished=False
        self.current=''; self.zones={}; self.owners={}; self.cards={}; self.original=set()
        self.heroes={}; self.events=[]; self.quests=Counter(); self.spent=0; self.mana=0
        self.spare=[]; self.deck=Counter(); self.title=''; self.lastDeck=None
        self.costs={}; self.locked=0; self.temp=0
        self.positions={}; self.offer=[]; self.choosing=False
        self.mulligan=True; self.last=stamp; self.start=stamp

    def feed(self,t,s):
        self.last=t
        if self.bg and not s.startswith(('PlayerID=', 'Player EntityID=')):
            self.bg.feed(self,t,s)
            return
        if s.startswith('Player EntityID='):
            m=re.search(r'EntityID=(\d+) PlayerID=(\d+).*lo=(\d+)',s)
            if m:
                eid,pid,account=m.groups()
                self.players[eid]=pid
                if account in self.accounts: self.me=pid
        elif s.startswith('PlayerID='):
            pid,_,name=s[9:].partition(', PlayerName=')
            if 'UNKNOWN' not in name: self.names[name]=pid
        elif s.startswith('GameType='):
            self.mode=s[12:].title()
            if self.mode=='Battlegrounds': self.bg=Tavern(card)
        elif s.startswith('FormatType='): self.format=s[14:].title()
        elif s.startswith(('FULL_ENTITY','SHOW_ENTITY','CHANGE_ENTITY')):
            m=re.search(r'(?:ID|Entity)=(.+?) CardID=(\S*)',s)
            if not m: return
            e=entity_id(m[1]); self.current=e
            if s.startswith('SHOW_ENTITY') and e in self.pending and m[2] and 'zone=DECK' not in s:
                self.events.append([self.pending.pop(e),False,card(m[2])[1]])
            if m[2] and (e not in self.original or not self.cards.get(e)): self.cards[e]=m[2]
        elif s.startswith('tag=') and self.current:
            tag,_,val=s[4:].partition(' value=')
            self.entity(self.current,tag,val)
        elif s.startswith(('TAG_CHANGE','HIDE_ENTITY')):
            self.current=''
            m=re.search(r'Entity=(.*?) tag=(\w+) value=(\S+)',s)
            if not m: return
            raw,tag,val=m.groups()
            if tag in ('ZONE','CONTROLLER','ZONE_POSITION','COST'):
                self.entity(entity_id(raw),tag,val)
                return
            if raw in ('1','GameEntity'):
                if tag=='TURN': self.turn=int(val); self.start=t
                if tag=='STEP' and val.startswith('MAIN_'):
                    if self.mulligan: self.start=t
                    self.mulligan=False
                if tag=='STATE' and val=='COMPLETE': self.finished=True
            pid=self.players.get(raw) or self.names.get(raw)
            if not pid: return
            if tag=='CURRENT_PLAYER' and val=='1': self.active=pid
            if pid!=self.me: return
            if tag=='MULLIGAN_STATE':
                self.choosing=val=='INPUT'
                if self.choosing and not self.offer:
                    self.offer=[self.cards[e] for e in sorted(self.zones,key=lambda e:self.positions.get(e,99))
                                if self.owners.get(e)==self.me and self.zones[e]=='HAND'
                                and e in self.cards and e in self.original and 'COIN' not in self.cards[e]]
            if tag=='CURRENT_PLAYER' and val=='0' and self.mana>self.spent:
                self.spare.append([(self.turn+1)//2,self.mana-self.spent])
            if tag=='OVERLOAD_LOCKED': self.locked=int(val)
            if tag=='TEMP_RESOURCES': self.temp=int(val)
            if tag=='RESOURCES': self.mana=int(val)
            if tag=='RESOURCES_USED': self.spent=int(val)
            if tag=='PLAYSTATE' and val in ('WON','LOST','TIED'): self.result=val.title()
        elif s.startswith('BLOCK_START BlockType=PLAY '):
            s=s.split(' EffectCardId=',1)[0]
            if 'zone=HAND ' in s and 'cardId= player=' in s and self.me:
                if 'player='+self.me+']' not in s:
                    self.pending[entity_id(s)]=(self.turn+1)//2
                return
            m=re.search(r'zone=(\w+).*?cardId=(\w+) player=(\d+)',s)
            if not m or not self.me: return
            zone,k,pid=m.groups()
            mine=pid==self.me
            if zone=='PLAY' and k in ('BE_013','BE_009','BE_017','BE_784') and mine:
                self.quests['Old God actions']+=1
            if zone!='HAND' or not k: return
            info=card(k)
            self.events.append([(self.turn+1)//2,mine,info[1]])
            if mine:
                self.quests['Cards played']+=1
                if info[4]=='SPELL': self.quests['Spells cast']+=1
                if info[5] in ('HOLY','SHADOW'): self.quests[info[5].title()+' spells']+=1
                if k.startswith('BE_'): self.quests['Black Empire cards']+=1
                if k in ('BE_778','BE_204','BE_012','BE_726','BE_771','BE_014'):
                    self.quests["C’Thun support plays"]+=1

    def entity(self,e,tag,val):
        if tag=='COST' and val.isdigit(): self.costs[e]=int(val)
        if tag=='ZONE_POSITION' and val.isdigit(): self.positions[e]=int(val)
        if tag=='ZONE': self.zones[e]=val
        if tag=='CONTROLLER': self.owners[e]=val
        if tag not in ('ZONE','CONTROLLER'): return
        if self.turn==0 and self.zones.get(e)=='DECK': self.original.add(e)
        if tag=='CONTROLLER' and e in self.cards and self.cards[e].startswith('HERO_'):
            cls=card(self.cards[e])[3]
            if cls: self.heroes.setdefault(val,cls)

    def snapshot(self,history=()):
        if self.bg: return self.bg.snapshot(self,history)
        mine=self.me
        hero=self.heroes.get(mine,'')
        other=next((v for k,v in self.heroes.items() if k!=mine and mine),'')
        seen=Counter(self.cards[e] for e in self.original if self.owners.get(e)==mine and e in self.cards and self.zones.get(e)!='DECK')
        if hero and not self.deck and seen!=self.lastDeck:
            self.lastDeck=seen
            self.title,self.deck=select_deck(self.folder/'Decks.log',self.stamp,hero,seen)
        left=self.deck-seen
        rows=[[card(k)[2],card(k)[1],v] for k,v in left.items()]
        total=sum(1 for e,z in self.zones.items() if z=='DECK' and self.owners.get(e)==mine)
        t=datetime.now()
        start=t.replace(microsecond=0)-timedelta(seconds=(seconds(t.strftime('%H:%M:%S'))-seconds(self.start))%86400)
        status=self.result or ('Ended' if self.finished else 'Mulligan' if self.mulligan else 'Your turn' if self.active==mine and mine else 'Their turn')
        opening=guide(self.offer,self.deck,card) if self.offer else {}
        tip=turn_tip(self,card) if status=="Your turn" else {}
        return dict(tip=tip,opening=opening,choosing=self.choosing and self.mulligan and not self.finished,key=self.key,title=self.title or label(hero) or 'Waiting for player',opponent=label(other),
            mode=' '.join(filter(None,[self.format,self.mode])),turn=(self.turn+1)//2,status=status,
            started=int(start.timestamp()),result=self.result,deck=sorted(rows),total=total,
            quests=dict(self.quests),events=self.events,spare=self.spare,clock=self.stamp[:5])

def lines(game,folder,data,history):
    for line in data:
        if b'GameState.DebugPrint' not in line:
            if game and game.bg and b'PowerTaskList.DebugPrintPower()' in line:
                if b'TAG_CHANGE Entity=GameEntity tag=TURN value=' in line:
                    value=line.rsplit(b'value=',1)[-1].strip()
                    if value.isdigit():game.bg.playback=int(value)
                elif b'TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE' in line:
                    game.bg.playback=0
            continue
        if b'GameState.DebugPrintPower() - ' not in line and b'GameState.DebugPrintGame() - ' not in line: continue
        s=line.split(b'() - ',1)[1].strip().decode('utf8','replace')
        t=line[2:18].decode('ascii','replace')
        if s=='CREATE_GAME': game=Game(folder,t)
        elif game and not game.finished:
            game.feed(t,s)
            if game.finished and game.result and game.mode in ('Ranked','Battlegrounds'):
                item=game.snapshot()
                if game.bg:
                    item.update(status='Complete',turn=game.bg.round,win=None,scout={})
                item['deck']=[]
                history[game.key]=item
    return game

def restore_boards(missing):
    # Reconstruct only saved matches from local logs. Never replace original snapshots.
    import sqlite3
    db=sqlite3.connect(DATA/'matches.sqlite3',timeout=10)
    try:
        for path in sorted(LOGS.glob('Hearthstone_*/Power.log'),reverse=True):
            wanted={key for key in missing if key.startswith(path.parent.name+'-')}
            if not wanted: continue
            game=None
            try:
                with path.open('rb') as stream:
                    while wanted:
                        block=stream.readlines(1024*1024)
                        if not block: break
                        batch={}
                        game=lines(game,path.parent,block,batch)
                        with db:
                            for key in wanted.intersection(batch):
                                board=batch[key].get('lastWarband')
                                if board:
                                    Archive.record_board(db,key,board)
                                wanted.remove(key)
            except (OSError,ValueError,IndexError,KeyError,sqlite3.Error):
                continue
    finally:
        db.close()


def monitor():
    os.umask(0o077)
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    store=Archive(DATA)
    missing=store.missing()
    if missing:
        if '--once' in sys.argv: restore_boards(missing)
        else:
            import threading
            threading.Thread(target=restore_boards,args=(missing,),daemon=True).start()
    history={}
    cached=None
    file=None
    offset=0
    game=None
    previous=''
    partial=b''
    while True:
        path=max(LOGS.glob('Hearthstone_*/Power.log'),default=None)
        message='Waiting for Hearthstone'
        if path:
            try: stat=path.stat()
            except FileNotFoundError: continue
            if file!=path or stat.st_size<offset:
                file,offset,game,partial=path,0,None,b''
            if stat.st_size>offset:
                with path.open('rb') as stream:
                    stream.seek(offset)
                    while True:
                        block=stream.read(1024*1024)
                        if not block: break
                        parts=(partial+block).split(b'\n')
                        partial=parts.pop()
                        game=lines(game,path.parent,parts,history)
                    offset=stream.tell()
            message='Waiting for a match'
            if game and not game.me: message='Local player not identified'
            elif game and not game.finished and time.time()-stat.st_mtime>180: message='Log paused'
            elif game and game.mode not in ('Ranked','Casual','Friendly','Vs_ai','Battlegrounds'): message='Waiting for constructed play'
            elif game: message=''
        if history:
            store.save(history)
            history.clear()
            cached=None
        today=datetime.now().date()
        version=store.db.execute('PRAGMA data_version').fetchone()[0]
        if cached!=(file,today,version):
            stats=store.stats(today)
            recent=store.recent(False,10)
            tavern=store.recent(True,5)
            session=store.session(file.parent.name) if file else {}
            cached=(file,today,version)
        payload=json.dumps(dict(message=message,match=game.snapshot(stats['0']['heroes']) if game and not message else {},
            wins=session.get('Won',0),losses=session.get('Lost',0),
            bgHistory=tavern,history=recent,stats=stats),separators=(',',':'))
        if payload!=previous:
            print(payload,flush=True)
            previous=payload
        if '--once' in sys.argv: break
        # Exit when the menu bar process disappears, even if the log is idle.
        if os.getppid()==1: break
        time.sleep(.6)

if __name__=='__main__':
    monitor()
