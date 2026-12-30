import unittest
from heroes import catalog,draft
from combat import Board

class Draft(unittest.TestCase):
    def setUp(self):
        self.board=Board()
        for pos,key in enumerate(('TB_BaconShop_HERO_28_SKIN_D','TB_BaconShop_HERO_17'),1):
            for msg in [f'FULL_ENTITY - Creating ID={pos} CardID={key}','tag=CONTROLLER value=6',
                        'tag=CARDTYPE value=HERO','tag=ZONE value=HAND',f'tag=ZONE_POSITION value={pos}']:
                self.board.feed(msg)
    def test_skin_and_history(self):
        h=dict(mode='Battlegrounds',status='Complete',title='Infinite Toki',place=3)
        rows=draft(self.board,'6',[h,dict(h,title='Tinker Town Toki',place=7),dict(h,place=0),
              dict(h,status='Recruit'),dict(h,mode='Ranked')])
        self.assertEqual((rows[0]['games'],rows[0]['average'],rows[0]['top']),(2,5,1))
        self.assertLess(rows[0]['personal'],0)
        self.assertEqual(rows[1]['games'],0)
        self.assertGreater(rows[1]['fit']['Mech'],0)
    def test_reroll(self):
        self.assertFalse(draft(self.board,'5',[]))
        self.board.feed('CHANGE_ENTITY - Updating Entity=[entityName=Hero id=2 zone=HAND zonePos=2 cardId=TB_BaconShop_HERO_17 player=6] CardID=TB_BaconShop_HERO_52')
        self.assertEqual(draft(self.board,'6',[])[1]['name'],'Deathwing')
        self.board.feed('TAG_CHANGE Entity=2 tag=ZONE value=GRAVEYARD')
        self.assertFalse(draft(self.board,'6',[]))
    def test_small_sample(self):
        win=dict(mode='Battlegrounds',status='Complete',title='Infinite Toki',place=1)
        once=draft(self.board,'6',[win])[0]
        repeated=draft(self.board,'6',[win]*10)[0]
        self.assertTrue(0<once['personal']<repeated['personal'])
