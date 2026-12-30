import unittest
from tracker import card
from combat import Board
from shop import read_shop,advise

def unit(i,art,atk=3,**kwargs):
    return dict(pos=i,art=art,atk=atk,hp=4,text='',flags=[],golden=False,price=3,**kwargs)

class Advisor(unittest.TestCase):
    def test_live_offer(self):
        b=Board()
        for s in ['FULL_ENTITY - Creating ID=41 CardID=BGS_119','tag=CONTROLLER value=12','tag=CARDTYPE value=MINION','tag=ZONE value=PLAY','tag=ZONE_POSITION value=3','tag=ATK value=4','tag=HEALTH value=1']:
            b.feed(s)
        self.assertFalse(read_shop(b,'4',card))
        for s in ['FULL_ENTITY - Creating ID=77 CardID=TB_BaconShop_DragBuy','tag=CONTROLLER value=4','tag=CARDTYPE value=MOVE_MINION_HOVER_TARGET','tag=ZONE value=PLAY','TAG_CHANGE Entity=77 tag=2442 value=41','TAG_CHANGE Entity=41 tag=HAS_DRAG_TO_BUY value=1','TAG_CHANGE Entity=77 tag=COST value=2']:
            b.feed(s)
        offer,=read_shop(b,'4',card)
        self.assertEqual((offer['pos'],offer['price'],offer['name']),(3,2,'Crackling Cyclone'))
        b.feed('TAG_CHANGE Entity=77 tag=ZONE value=REMOVEDFROMGAME')
        self.assertFalse(read_shop(b,'4',card))
        b.feed('TAG_CHANGE Entity=77 tag=ZONE value=PLAY')
        b.feed('TAG_CHANGE Entity=41 tag=CONTROLLER value=4')
        b.feed('TAG_CHANGE Entity=41 tag=ZONE value=HAND')
        self.assertFalse(read_shop(b,'4',card))
    def test_eligibility(self):
        offer=unit(4,'new',100)
        self.assertFalse(advise([], [offer],2,[]))
        self.assertFalse(advise([], [offer],3,['x']*10))
        self.assertIsNone(advise([], [offer],3,[])['sell'])
        board=[unit(i,str(i)) for i in range(1,8)]
        self.assertFalse(advise(board,[unit(1,'weak',1)],3,[]))
        board[0]['golden']=True
        board[1]['text']='After you summon a Beast, give it +2/+2.'
        board[2]['art']=board[3]['art']='pair'
        self.assertEqual(advise(board,[offer],3,[])['sell']['pos'],5)
        triple=advise(board,[offer,unit(2,'pair')],3,[])
        self.assertEqual(triple['reason'],'Triple')
        self.assertIsNone(triple['sell'])
    def test_tribe(self):
        board=[unit(1,'a',tribes=['BEAST']),unit(2,'b',tribes=['BEAST'])]
        choices=[unit(1,'c',tribes=['MECHANICAL']),unit(2,'d',tribes=['BEAST'])]
        self.assertEqual(advise(board,choices,3,[])['buy']['pos'],2)
    def test_spell_offer(self):
        from shop import recommend
        b=Board()
        for msg in ['FULL_ENTITY - Creating ID=30 CardID=EBG_Spell_014','tag=CARDTYPE value=BATTLEGROUND_SPELL','tag=CONTROLLER value=9','tag=ZONE value=PLAY','tag=ZONE_POSITION value=6','FULL_ENTITY - Creating ID=31 CardID=TB_BaconShop_DragBuy_Spell','tag=CARDTYPE value=MOVE_MINION_HOVER_TARGET','tag=ZONE value=PLAY','tag=CONTROLLER value=1','tag=2442 value=30','tag=COST value=1']:
            b.feed(msg)
        mine=[unit(1,'a'),unit(2,'b',20)]
        self.assertFalse(recommend(b,'1',card,mine,0,4,2))
        pick=recommend(b,'1',card,mine,1,4,2)
        self.assertEqual(pick['buy']['pos'],6)
        self.assertEqual(pick['target']['pos'],2)
        b.feed('TAG_CHANGE Entity=30 tag=ZONE value=HAND')
        self.assertFalse(recommend(b,'1',card,mine,2,4,2))
    def test_toki(self):
        from shop import recommend
        b=Board()
        for msg in ['FULL_ENTITY - Creating ID=5 CardID=TB_BaconShop_HP_028','tag=CONTROLLER value=1','tag=CARDTYPE value=HERO_POWER','tag=ZONE value=PLAY','tag=HAS_ACTIVATE_POWER value=1','tag=COST value=1']:
            b.feed(msg)
        def pick(gold=4):
            return recommend(b,'1',card,[],gold,4,2)
        self.assertFalse(pick(3))
        self.assertEqual(pick()['buy']['kind'],'power')
        for tag in ['HEROPOWER_ACTIVATIONS_THIS_TURN','EXHAUSTED','HERO_POWER_DISABLED']:
            b.feed(f'TAG_CHANGE Entity=5 tag={tag} value=1')
            self.assertFalse(pick())
            b.feed(f'TAG_CHANGE Entity=5 tag={tag} value=0')
            self.assertTrue(pick())
        b.feed('TAG_CHANGE Entity=5 tag=CONTROLLER value=9')
        self.assertFalse(pick())
    def test_passive_and_triple(self):
        from shop import actions,power_plan
        b=Board()
        for msg in ['FULL_ENTITY - Creating ID=5 CardID=TB_BaconShop_HP_048','tag=CONTROLLER value=1','tag=CARDTYPE value=HERO_POWER','tag=ZONE value=PLAY','tag=HIDE_COST value=1']:
            b.feed(msg)
        self.assertEqual(actions(b,'1',card),([],[],True))
        b.feed('TAG_CHANGE Entity=5 tag=TAG_SCRIPT_DATA_NUM_1 value=0')
        self.assertEqual(actions(b,'1',card),([],[],False))
        power=dict(art='TB_BaconShop_HP_102',price=3)
        mine=[unit(1,'BGS_119'),unit(2,'BGS_119')]
        self.assertEqual(power_plan(power,mine,4,2,3,[],[])[1],'Complete a triple')
    def test_level_curve(self):
        from shop import tavern_plan
        def plan(gold,turn,tier,mine,price,previous=''):
            return tavern_plan({},mine,[unit(1,'a')],[],[],gold,turn,tier,{'level':price},False,previous)
        self.assertEqual(plan(4,2,1,[unit(1,'b')],4)['action'],'level')
        self.assertFalse(plan(3,2,1,[unit(1,'b')],4))
        self.assertFalse(plan(4,2,1,[],4))
        self.assertFalse(plan(8,6,4,[unit(i,str(i)) for i in range(7)],8,'Loss'))
        self.assertFalse(plan(10,12,6,[unit(i,str(i)) for i in range(7)],0))
    def test_roll_and_freeze(self):
        from shop import tavern_plan
        buttons={'roll':1,'freeze':0}
        mine=[unit(1,'a'),unit(2,'a')]
        def plan(offers,gold,frozen=False):
            return tavern_plan({},mine,offers,[],[],gold,6,3,buttons,frozen,'Loss')
        offer=unit(2,'a')
        self.assertEqual(plan([offer],0)['target'],offer)
        self.assertEqual(plan([offer],1)['action'],'freeze')
        self.assertFalse(plan([offer],1,True))
        weak=unit(1,'b')
        self.assertEqual(plan([weak],1)['action'],'roll')
        self.assertFalse(plan([weak],1,True))
        self.assertFalse(plan([weak],0))
        buttons['roll']=0
        self.assertEqual(plan([weak],0)['price'],0)
    def test_button_cost_update(self):
        from shop import tavern_buttons
        b=Board()
        for msg in ['FULL_ENTITY - Creating ID=7 CardID=TB_BaconShopTechUp02_Button','tag=CONTROLLER value=1','tag=CARDTYPE value=GAME_MODE_BUTTON','tag=TECH_LEVEL value=2','tag=ZONE value=PLAY','tag=COST value=5','TAG_CHANGE Entity=7 tag=COST value=4']:
            b.feed(msg)
        self.assertEqual(tavern_buttons(b,'1',1)[0],{'level':4})
        self.assertFalse(tavern_buttons(b,'1',2)[0])
