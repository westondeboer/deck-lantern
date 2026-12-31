import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from archive import Archive, played_day
from heroes import draft
from combat import Board


class MatchArchive(unittest.TestCase):
    today=date(2026,12,30)

    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)

    def store(self):
        db=Archive(self.path)
        self.addCleanup(db.db.close)
        return db

    def game(self,age,place=1,**changes):
        key=(self.today-timedelta(days=age)).strftime('Hearthstone_%Y_%m_%d_09_00_00-10:00:00.0123456')
        g=dict(key=key,mode='Battlegrounds',status='Complete',title='Infinite Toki',
               place=place,actions=[['buy',1]],result='Won')
        return key,dict(g,**changes)

    def test_migration_retains_full_history(self):
        games=dict(self.game(i) for i in range(125))
        file=self.path/'matches.json'
        original=json.dumps(games)
        file.write_text(original)
        store=self.store()
        key,g=self.game(0)
        store.save({key:dict(g,actions=[])})
        store.save(dict([self.game(126)]))
        reopened=self.store()
        self.assertEqual(len(reopened.recent(True,200)),126)
        self.assertEqual(reopened.recent(True,1),[g])
        self.assertEqual(file.read_text(),original)

    def test_windows_and_aliases(self):
        db=self.store()
        db.save(dict([self.game(0,1),self.game(29,3,title='Tinker Town Toki'),
                      self.game(30,5),self.game(89,7),self.game(90,8),
                      self.game(3,0),self.game(4,mode='Wild Ranked'),self.game(5,status='Recruit')]))
        stats=db.stats(self.today)
        recent,quarter,alltime=[stats[k]['heroes']['Infinite Toki'] for k in ('30','90','0')]
        self.assertEqual((recent['games'],quarter['games'],alltime['games']),(2,4,5))
        self.assertEqual((alltime['top'],alltime['first'],alltime['average']),(2,1,4.8))
        self.assertEqual((stats['0']['matches'],stats['0']['bg']),(8,7))
        self.assertEqual(db.session('Hearthstone_2026_12_26_09_00_00'),{'Won':1})

    def test_recent_finishes_influence_pick(self):
        db=self.store()
        db.save(dict([self.game(0,1),self.game(100,8)]))
        stats=db.stats(self.today)['0']['heroes']
        b=Board()
        for pos,key in enumerate(('TB_BaconShop_HERO_28_SKIN_D','TB_BaconShop_HERO_17'),1):
            for event in [f'FULL_ENTITY - Creating ID={pos} CardID={key}','tag=CONTROLLER value=6',
                          'tag=CARDTYPE value=HERO','tag=ZONE value=HAND',f'tag=ZONE_POSITION value={pos}']:
                b.feed(event)
        pick=draft(b,'6',stats)[0]
        self.assertEqual(pick['average'],4.5)
        self.assertGreater(pick['personal'],0)

    def test_midnight(self):
        self.assertEqual(played_day('Hearthstone_2026_12_31_23_00_00-00:03:20.1',{}),'2027-01-01')

    def test_last_warband(self):
        from archive import composition
        self.assertIsNone(composition([]))
        self.assertEqual(composition([['MECHANICAL']]*4 + [[],['BEAST'],['ALL']]),'Mech')
        self.assertEqual(composition([['BEAST']]*3 + [['DEMON']]*3 + [['ALL']]),'Mixed')
        self.assertEqual(composition([['BEAST','DEMON']]*4 + [['BEAST']]*3),'Mixed')
        self.assertEqual(composition([['DEMON']]*2),'Mixed')

    def test_backfill_and_strength(self):
        db=self.store()
        games=dict(self.game(i,1 if i<3 else 8) for i in range(7))
        db.save(games)
        self.assertEqual(len(db.missing()),7)
        with db.db:
            for i,key in enumerate(games):
                tribe='BEAST' if i<3 else 'DEMON' if i<6 else 'MECHANICAL'
                db.record_board(db.db,key,[[tribe]]*7)
                db.record_board(db.db,key,[['MURLOC']]*7)
        self.assertFalse(db.missing())
        stats=db.stats(self.today)['0']['tribes']
        self.assertEqual(set(stats),{'Beast','Demon','Mech'})
        self.assertGreater(stats['Beast']['adjustment'],0)
        self.assertLess(stats['Demon']['adjustment'],0)
        self.assertNotIn('adjustment',stats['Mech'])
        self.assertEqual(db.recent(True,1)[0],next(iter(games.values())))

    def test_tribe_periods(self):
        db=self.store()
        db.save(dict(self.game(i,lastWarband=[['ELEMENTAL']]*5) for i in (0,31,91)))
        stats=db.stats(self.today)
        self.assertEqual([stats[k]['tribes']['Elemental']['games'] for k in ('30','90','0')],[1,2,3])
        self.assertTrue(stats['30']['tribes']['Elemental']['eligible'])
