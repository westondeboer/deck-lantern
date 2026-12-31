"""Local match storage. Keep full snapshots on disk and aggregate only placement columns."""
from collections import Counter
from datetime import date, datetime, timedelta
import json
import re
import sqlite3

import heroes


def played_day(key, game):
    # Folder dates represent session launch. A match after midnight can be on the next day.
    stamp = re.match(r'Hearthstone_(\d{4})_(\d\d)_(\d\d)_(\d\d)_(\d\d)_(\d\d)-(\d\d):(\d\d):(\d\d)', key)
    if stamp:
        parts = tuple(map(int, stamp.groups()))
        day = date(*parts[:3])
        return (day + timedelta(days=parts[6:] < parts[3:6])).isoformat()
    if game.get('started'):
        return datetime.fromtimestamp(game['started']).date().isoformat()
    return ''  # Unknown dates count toward lifetime only.


def composition(board):
    """A tribe must cover most of the board and at least three slots."""
    if not board or len(board)>7:
        return None
    counts=Counter(heroes.TRIBES[t] for unit in board for t in set(unit) if t in heroes.TRIBES)
    leaders=[tribe for tribe,n in counts.items() if n>=3 and n*2>len(board)]
    return leaders[0] if len(leaders)==1 else 'Mixed'


def weighted(rows, group, name):
    games=total=0
    for period,weight in [('0',.25),('90',.25),('30',.5)]:
        part=rows[period][group].get(name,{})
        games+=weight*part.get('games',0)
        total+=weight*part.get('total',0)
    return games,total


class Archive:
    def __init__(self, directory):
        self.db = sqlite3.connect(directory / 'matches.sqlite3', timeout=10)
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS matches (
                id TEXT PRIMARY KEY, day TEXT NOT NULL, mode TEXT NOT NULL,
                hero TEXT, place INTEGER, result TEXT, snapshot TEXT NOT NULL)''')
            self.db.execute('CREATE INDEX IF NOT EXISTS recent ON matches(mode,day,id)')
            self.db.execute('CREATE INDEX IF NOT EXISTS placements ON matches(hero,day,place)')
            self.db.execute("""CREATE TABLE IF NOT EXISTS warbands (
                id TEXT PRIMARY KEY REFERENCES matches(id), tribe TEXT NOT NULL, board TEXT NOT NULL)""")
        old = directory / 'matches.json'
        if old.exists():
            self.save(json.loads(old.read_bytes()))

    def save(self, games):
        with self.db:
            for key, g in games.items():
                hero, place = heroes.finish(g)
                self.db.execute('INSERT INTO matches VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING',
                                (key, played_day(key,g), g.get('mode',''), hero, place,
                                 g.get('result',''), json.dumps(g,separators=(',',':'))))

                if place and g.get('lastWarband'):
                    self.record_board(self.db,key,g['lastWarband'])

    @staticmethod
    def record_board(db,key,board):
        tribe=composition(board)
        if tribe:
            db.execute('INSERT OR IGNORE INTO warbands VALUES (?,?,?)',(key,tribe,json.dumps(board)))

    def missing(self):
        return {r[0] for r in self.db.execute("""SELECT id FROM matches
            WHERE hero IS NOT NULL AND id NOT IN (SELECT id FROM warbands)""")}

    def recent(self, bg, count):
        op = '=' if bg else '!='
        return [json.loads(row[0]) for row in self.db.execute(
            f'SELECT snapshot FROM matches WHERE mode {op} ? ORDER BY day DESC,id DESC LIMIT ?',
            ('Battlegrounds', count))]

    def session(self, folder):
        return dict(self.db.execute("""SELECT result,count(*) FROM matches
            WHERE mode!='Battlegrounds' AND id>=? AND id<? GROUP BY result""",
            (folder+'-',folder+'.')))

    def stats(self, today):
        windows = {}
        for days in (30,90,0):
            start = (today-timedelta(days=days-1)).isoformat() if days else ''
            end = today.isoformat() if days else '9999-12-31'
            counts = dict(self.db.execute('SELECT mode,count(*) FROM matches WHERE day BETWEEN ? AND ? GROUP BY mode',(start,end)))
            rows = {}
            for hero,n,total,top,first in self.db.execute('''SELECT hero,count(*),sum(place),sum(place<=4),sum(place=1)
                    FROM matches WHERE hero IS NOT NULL AND day BETWEEN ? AND ? GROUP BY hero''',(start,end)):
                rows[hero] = dict(name=hero,art=heroes.portraits.get(hero,''), games=n,total=total,
                                  average=round(total/n,2),top=top,first=first)
            tribes={}
            for tribe,n,total,top,first in self.db.execute("""SELECT tribe,count(*),sum(place),sum(place<=4),sum(place=1)
                    FROM matches JOIN warbands USING(id) WHERE day BETWEEN ? AND ? AND place IS NOT NULL GROUP BY tribe""",(start,end)):
                tribes[tribe]=dict(name=tribe,games=n,total=total,average=round(total/n,2),top=top,first=first)
            windows[str(days)] = dict(heroes=rows,tribes=tribes,matches=sum(counts.values()),bg=counts.get('Battlegrounds',0))
        games=total=0
        for name,row in windows['0']['heroes'].items():
            n,places=weighted(windows,'heroes',name)
            games+=n
            total+=places
            row['personal']=heroes.personal(n,places)
        # Compare each tribe with this player's usual finish, shrinking small samples.
        for name,row in windows['0']['tribes'].items():
            if name=='Mixed' or row['games']<3 or not games: continue
            n,places=weighted(windows,'tribes',name)
            for window in windows.values():
                if name in window['tribes']:window['tribes'][name]['eligible']=True
            row['adjustment']=round(max(-8,min(8,10*(n*total/games-places)/(n+6))),2)
        return windows
