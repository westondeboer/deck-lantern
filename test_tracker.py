import unittest,base64
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tracker import Game,decode,lines,select_deck

class Matches(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.game=Game(self.folder,'12:00:00.0000000')
        self.game.accounts={'88'}
        self.history={}
        self.send('Player EntityID=2 PlayerID=1 GameAccountId=[hi=0 lo=88]',
                  'Player EntityID=3 PlayerID=2 GameAccountId=[hi=0 lo=99]',
                  'PlayerID=1, PlayerName=Local')
    def send(self,*msgs):
        data=[('D 12:00:00.0000000 GameState.DebugPrintPower() - '+msg).encode() for msg in msgs]
        self.game=lines(self.game,self.folder,data,self.history)
    def test_concealed(self):
        self.send('BLOCK_START BlockType=PLAY Entity=[id=8 zone=HAND cardId= player=2] EffectCardId=0 Target=[id=9 zone=HAND cardId=BE_778 player=1]')
        self.assertFalse(self.game.events)
        self.send('SHOW_ENTITY - Updating Entity=[id=8 zone=HAND cardId= player=2] CardID=BE_204')
        self.assertEqual(self.game.events,[[0,False,'Gargantuan Slitherer']])
        self.assertFalse(self.game.quests)
    def test_mulligan(self):
        self.send('FULL_ENTITY - Creating ID=5 CardID=', 'tag=ZONE value=DECK','tag=CONTROLLER value=1','TAG_CHANGE Entity=1 tag=TURN value=1')
        self.game.deck=Counter({'BE_778':2,'fixture':28})
        self.send('SHOW_ENTITY - Updating Entity=5 CardID=BE_778','tag=ZONE value=HAND')
        self.assertEqual(sum(x[2] for x in self.game.snapshot()['deck']),29)
        self.send('HIDE_ENTITY - Entity=[id=5 zone=HAND] tag=ZONE value=DECK')
        self.assertEqual(sum(x[2] for x in self.game.snapshot()['deck']),30)
    def test_history(self):
        self.send('GameType=GT_RANKED','TAG_CHANGE Entity=Local tag=PLAYSTATE value=WON','TAG_CHANGE Entity=GameEntity tag=STATE value=COMPLETE')
        self.assertEqual(len(self.history),1)
        self.assertEqual(next(iter(self.history.values()))['result'],'Won')
        self.assertNotIn('Local',str(self.history))
    def test_support(self):
        self.send('BLOCK_START BlockType=PLAY Entity=[id=10 zone=HAND cardId=BE_778 player=1]')
        self.assertEqual(self.game.quests["C’Thun support plays"],1)
        self.assertEqual(self.game.quests['Old God actions'],0)
    def test_midnight(self):
        # Synthetic Rogue deck with 15 pairs for testing midnight rollover.
        raw=bytes([0,1,1,1,0xa2,7,0,15,*range(1,16),0,0])
        code=base64.b64encode(raw).decode()
        path=self.folder/'Decks.log'
        path.write_text(''.join('I 23:59:58.0000000 '+x+'\n' for x in ['Finding Game With Deck:','### Rogue','# Deck ID: 1',code]))
        name,deck=select_deck(path,'00:00:04','ROGUE',{})
        self.assertEqual((name,sum(deck.values())),('Rogue',30))
    def test_opening(self):
        self.send('GameType=GT_RANKED')
        for i,k in enumerate(['TOY_505','CS2_146','TOY_505'],1):
            self.send(f'FULL_ENTITY - Creating ID={i+20} CardID=', 'tag=ZONE value=DECK','tag=CONTROLLER value=1', f'SHOW_ENTITY - Updating Entity={i+20} CardID={k}','tag=ZONE value=HAND',f'tag=ZONE_POSITION value={i}')
        self.send('TAG_CHANGE Entity=Local tag=MULLIGAN_STATE value=INPUT')
        snap=self.game.snapshot()
        self.assertTrue(snap['choosing'])
        self.assertEqual([r[1] for r in snap['opening']['picks']],['Keep','Keep','Replace'])
        self.send('TAG_CHANGE Entity=Local tag=MULLIGAN_STATE value=DONE')
        self.assertFalse(self.game.snapshot()['choosing'])
    def test_turn(self):
        g=self.game
        g.active=g.me
        g.mulligan=False
        g.mana=3
        g.cards={'x':'TOY_505','y':'CS2_146','z':'CS2_146'}
        g.zones=dict.fromkeys(g.cards,'HAND')
        g.owners={'x':g.me,'y':g.me,'z':'2'}
        tip=g.snapshot()['tip']
        self.assertEqual(tip['steps'],[['Toy Boat',2],['Southsea Deckhand',1]])
        self.assertEqual(len(tip['hand']),2)
        g.spent=2
        self.assertNotIn(['Toy Boat',2],g.snapshot()['tip']['steps'])
        g.active='2'
        self.assertFalse(g.snapshot()['tip'])
    def test_bg(self):
        self.send('GameType=GT_BATTLEGROUNDS','TAG_CHANGE Entity=GameEntity tag=TURN value=1',
            'BLOCK_START BlockType=PLAY Entity=[entityName=Refresh id=8 zone=PLAY zonePos=0 cardId=BG_Reroll player=1] Target=0')
        self.assertEqual(self.game.snapshot()['counts'],{'Roll':1})
        self.send('TAG_CHANGE Entity=GameEntity tag=TURN value=2')
        for player in (1,2):
            self.send(f'FULL_ENTITY - Creating ID={player+10} CardID=ABC','tag=CARDTYPE value=MINION',f'tag=CONTROLLER value={player}','tag=ZONE value=PLAY','tag=ATK value=2','tag=HEALTH value=2')
        self.send('TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START')
        fight=self.game.snapshot()['fights'][0]
        self.assertEqual(fight['odds'],[0,100,0])
        self.assertFalse(fight['outcome'])
        self.send('TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_END')
        self.assertEqual(fight['outcome'],'Tie')
        self.assertFalse(self.game.events)
    def test_scout_rematch(self):
        self.send('GameType=GT_BATTLEGROUNDS','TAG_CHANGE Entity=Local tag=NEXT_OPPONENT_PLAYER_ID value=4',
                  'TAG_CHANGE Entity=GameEntity tag=TURN value=2')
        for eid,owner,pos in [(20,1,1),(21,14,2),(22,14,1)]:
            self.send(f'FULL_ENTITY - Creating ID={eid} CardID=BGS_119','tag=CARDTYPE value=MINION',f'tag=CONTROLLER value={owner}','tag=ZONE value=PLAY',f'tag=ZONE_POSITION value={pos}',f'tag=ATK value={eid}','tag=HEALTH value=2')
        self.send('TAG_CHANGE Entity=GameEntity tag=STEP value=MAIN_START')
        self.game.bg.playback=2
        self.send('TAG_CHANGE Entity=Local tag=NEXT_OPPONENT_PLAYER_ID value=3',
                  'TAG_CHANGE Entity=GameEntity tag=TURN value=3')
        self.assertEqual(self.game.snapshot()['win'],0)
        self.game.bg.playback=3
        self.assertFalse(self.game.snapshot()['scout'])
        self.assertIsNone(self.game.snapshot()['win'])
        self.send('TAG_CHANGE Entity=Local tag=NEXT_OPPONENT_PLAYER_ID value=4','TAG_CHANGE Entity=22 tag=ATK value=99')
        scout=self.game.snapshot()['scout']
        self.assertEqual(scout['round'],1)
        self.assertEqual(scout['units'],[[1,'Crackling Cyclone',22,2],[2,'Crackling Cyclone',21,2]])
    def test_positions(self):
        from positioning import suggested_order as order
        a=dict(pos=1,atk=3,hp=4,text='',flags=[])
        b=dict(a,pos=2,atk=10,flags=['Taunt'])
        c=dict(a,pos=3,atk=1)
        self.assertEqual(order([a,b,c],[]),[b,a,c])
        self.assertEqual(order([a,b,c],[dict(a,flags=['Taunt'],hp=9)])[0],b)
        self.assertEqual(order([a,b,c],[dict(a,flags=['Shield','Taunt'])])[0],c)
        self.assertEqual(order([a,b,c],[dict(a,text='Also damages the enemies next to whomever this attacks.')])[-1],b)
        adjacent=[a,dict(b,text='Give adjacent minions +2 Attack.'),c]
        self.assertEqual(order(adjacent,[]),adjacent)
        for size in range(8):
            mine=[dict(a,pos=i+1,atk=i%3) for i in range(size)]
            result=order(mine,[b])
            self.assertEqual(sorted(x['pos'] for x in result),list(range(1,size+1)))
            self.assertEqual(order(result,[b]),result)
    def test_jungle_king(self):
        from positioning import lineup,suggested_order
        from tracker import card
        from combat import Board
        b=Board()
        for msg in ['FULL_ENTITY - Creating ID=10 CardID=BG34_PreMadeChamp_004','tag=CONTROLLER value=1','tag=CARDTYPE value=MINION','tag=ZONE value=PLAY','tag=ZONE_POSITION value=1','tag=ATK value=73','tag=HEALTH value=76','tag=STEALTH value=1']:
            b.feed(msg)
        self.assertIn('Base effect',lineup(b,'1',card,True)[0]['text'])
        for amount in [160,164]:
            for i in (1,2):
                b.feed(f'TAG_CHANGE Entity=10 tag=TAG_SCRIPT_DATA_NUM_{i} value={amount}')
            king=lineup(b,'1',card,True)[0]
            self.assertIn(f'+{amount}/+{amount}',king['text'])
            self.assertEqual((king['atk'],king['hp']),(73,76))
            self.assertIn('Stealth',king['flags'])
            other=dict(king,art='other',pos=2,atk=3)
            self.assertEqual(suggested_order([king,other],[])[-1],king)
    def test_buff_tracking(self):
        from combat import Board
        from positioning import lineup
        from tracker import card
        b=Board()
        for msg in ['FULL_ENTITY - Creating ID=10 CardID=BGS_119','tag=CONTROLLER value=1','tag=CARDTYPE value=MINION','tag=ZONE value=PLAY','tag=ZONE_POSITION value=1','tag=ATK value=31','tag=HEALTH value=30','tag=CANT_ATTACK value=1','SHOW_ENTITY - Updating Entity=20 CardID=BG28_897e','tag=CARDTYPE value=ENCHANTMENT','tag=ATTACHED value=10','tag=ZONE value=PLAY','tag=TAG_SCRIPT_DATA_NUM_1 value=28','tag=TAG_SCRIPT_DATA_NUM_2 value=28']:
            b.feed(msg)
        unit=lineup(b,'1',card,True)[0]
        self.assertEqual(unit['buffs'],['Dished Out +28/+28'])
        self.assertNotIn('Cannot attack',unit['flags'])
        self.assertEqual(unit['atk'],31)
        b.feed('TAG_CHANGE Entity=20 tag=ZONE value=REMOVEDFROMGAME')
        b.feed('TAG_CHANGE Entity=10 tag=SILENCED value=1')
        new=lineup(b,'1',card,True)[0]
        self.assertFalse(new['buffs'])
        self.assertFalse(new['text'])
        self.assertEqual(unit['buffs'],['Dished Out +28/+28'])
    def test_live_keywords_and_macaw(self):
        from positioning import suggested_order as order
        a=dict(pos=1,atk=6,hp=5,text='',flags=[])
        b=dict(a,pos=2,atk=4)
        self.assertEqual(order([a,b],[])[0],a)
        b['flags']=['Windfury','Reborn']
        self.assertEqual(order([a,b],[])[0],b)
        a.update(text='Deathrattle: Get a Banana.',flags=['Deathrattle'])
        b.update(text='Deathrattle: Give your Beasts +4/+4.',flags=['Deathrattle'])
        c=dict(a,pos=3,text='Rally: Trigger your left-most Deathrattle.',flags=['Rally'])
        self.assertEqual(order([a,b,c],[]),[c,b,a])
