"""Local, one-purchase-at-a-time Battlegrounds advice."""
from collections import Counter
from positioning import details,lineup

def read_shop(board,me,card):
    # 2442 links a Drag To Buy action to its offer in Power.log.
    prices={}
    for e,u in board.units.items():
        if (board.ids.get(e)=='TB_BaconShop_DragBuy' and u.get('ZONE')=='PLAY'
                and u.get('CONTROLLER')==me and u.get('COST','').isdigit() and u.get('2442')):
            prices[u['2442']]=int(u['COST'])
    if not prices:return []
    offers=lineup(board,me,card,False,prices)
    return [m for m in offers if m['name']!='Unknown' and m['art'] in details]

def hand_cards(board,me):
    return [board.ids.get(e,'') for e,u in board.units.items()
            if u.get('CONTROLLER')==me and u.get('ZONE')=='HAND' and u.get('CARDTYPE') in ('MINION','SPELL','BATTLEGROUND_SPELL')]

def engine(m):
    text=m['text'].lower()
    return any(t in text for t in ('whenever','after you','after a friendly','at the end of','at the start of','start of combat','adjacent','left-most','your other','your deathrattles','your battlecries','extra time','rally:'))

def strength(m):
    flags=set(m['flags'])
    atk,hp=m['atk'],m['hp']
    score=(atk+hp)**0.65
    if 'Shield' in flags:score+=2+atk**0.5
    if 'Reborn' in flags:score+=2
    if flags & {'Venomous','Poisonous'}:score+=6
    if 'Windfury' in flags:score+=atk**0.5
    if 'Deathrattle' in flags and 'summon' in m['text'].lower():score+=2
    return score

def advise(mine,offers,gold,hand,brann=False):
    if not offers or len(hand)>=10:return {}
    copies=Counter(m['art'] for m in mine if not m['golden'])
    copies.update(k for k in hand if k in details and details[k][0]==k)
    counts=Counter(t for m in mine for t in m.get('tribes',[]) if t!='ALL')
    core={t for t,n in counts.items() if n>=2}
    def matches(m):
        tribes=set(m.get('tribes',[]))
        return bool(core.intersection(tribes) or (core and 'ALL' in tribes))
    def protected(m):
        return (m['golden'] or copies[m['art']]>=2 or engine(m)
                or bool({'Venomous','Poisonous'}.intersection(m['flags']))
                or any('adjacent' in x['text'].lower() and abs(x['pos']-m['pos'])==1 for x in mine))
    def value(m):
        return strength(m)+(4 if matches(m) else 0)
    replaceable=[m for m in mine if not protected(m)]
    weakest=min(replaceable,key=value,default=None)
    choices=[]
    for m in offers:
        if m['price']>gold:continue
        same=0 if m['golden'] else copies[m['art']]
        triple=same==2
        text=m['text'].lower()
        support=any(t.lower() in text for t in core)
        synergy=matches(m) and any(any(t.lower() in x['text'].lower() for t in core.intersection(m.get('tribes',[]))) for x in mine)
        score=value(m)+3*support+2*synergy+3*(same==1)
        battlecry=brann and 'battlecry' in text
        if battlecry:score+=5
        sell=None
        if len(mine)>=7 and not triple:
            if not weakest or weakest['art']==m['art'] or score<value(weakest)*1.25+1:continue
            sell=weakest
        reason=('Triple' if triple else 'Brann progress' if battlecry else 'Pair' if same else 'Tribe synergy' if matches(m) or support else 'Board upgrade' if sell else 'Board strength')
        choices.append(((triple,score,-m['price']),dict(buy=m,sell=sell,reason=reason)))
    return max(choices,key=lambda item:item[0])[1] if choices else {}

def actions(board,me,card):
    """Resolve actual prices from the active buy buttons and local hero power."""
    spells=[]
    powers=[]
    brann=False
    for e,u in board.units.items():
        if u.get('ZONE')!='PLAY' or u.get('CONTROLLER')!=me:continue
        key=board.ids.get(e,'')
        if key=='TB_BaconShop_DragBuy_Spell':
            v=board.units.get(u.get('2442'),{})
            if (v.get('CARDTYPE')!='BATTLEGROUND_SPELL' or v.get('ZONE')!='PLAY'
                    or v.get('CONTROLLER')==me or v.get('HAS_DRAG_TO_BUY')=='0'
                    or not u.get('COST','').isdigit()):continue
            key=board.ids.get(u['2442'],'')
            pos=int(v.get('ZONE_POSITION',0))
            if key not in details or not 1<=pos<=7:continue
            spells.append(dict(kind='spell',art=key,name=card(key)[1],text=details[key][1],
                               pos=pos,price=int(u['COST'])))
        elif u.get('CARDTYPE')=='HERO_POWER' and key in details:
            if key=='TB_BaconShop_HP_048':
                brann=int(u.get('TAG_SCRIPT_DATA_NUM_1',4))>0
                continue
            limit=2 if key in ('BG20_HERO_103p','BG26_HERO_102p','BG26_HERO_102p2') else 1
            if (u.get('HAS_ACTIVATE_POWER')!='1' or int(u.get('HEROPOWER_ACTIVATIONS_THIS_TURN',0))>=limit
                    or any(int(u.get(t,0)) for t in ('EXHAUSTED','HIDE_COST','HERO_POWER_DISABLED'))):continue
            price=int(u.get('COST',card(key)[2]))
            if price<0:continue
            powers.append(dict(kind='power',art=key,name=card(key)[1],text=details[key][1],price=price))
    return spells,powers,brann

def spell_plan(spell,mine,offers,turn,hand):
    """Return a priority and a legal board target or timing cue for known spells."""
    k=spell['art']
    n=len(mine)
    def target(group,score,weight=strength):
        if group:return score,'Cast on #'+str(max(group,key=weight)['pos'])
    def tribe(name):
        return [m for m in mine if set(m['tribes']).intersection((name,'ALL'))]
    if k=='BG28_571':return None  # Costs health, not gold.
    if k=='BG28_800':return 51,'Gold next turn'
    if k=='BG28_805' and turn<=7:return 75,'Grow max gold'
    if k=='BG28_827':return 48,'Before rolling'
    if k=='BG28_810' and len(hand)<9:return 35,'Bank 1 gold'
    if k=='BG28_504' and n<7:return 58,'Fill a slot'
    if k=='BG28_512' and offers and n<7:return 62,'Steal a minion'
    if k=='BG28_507':return target([m for m in mine if 'Shield' not in m['flags']],83,lambda m:m['atk'])
    if k=='BG28_838':return target([m for m in mine if max(m['atk'],m['hp'])<20],78,lambda m:-strength(m))
    if k=='BG28_845' and n>=3:
        groups=[tribe(t) for t in {t for m in mine for t in m['tribes']} if t!='ALL']
        largest=max(groups,key=len,default=[])
        if len(largest)>=3:return target([m for m in largest if 'ALL' not in m['tribes']],70)
    if k in ('BG28_503','BG28_825','BG28_520'):
        return target([m for m in mine if not engine(m) and 'Taunt' not in m['flags']],41,lambda m:m['hp'])
    if k in ('BG28_607','BG36_880') and len(offers)>=3:return target(tribe('DEMON'),79)
    if k=='BG35_911' and offers:return target(tribe('ELEMENTAL'),75)
    if k=='BG37_900':return target(tribe('UNDEAD'),42)
    if k=='BG37_320' and len(tribe('BEAST'))>=2:return 78,'Buff your Beasts'
    if k=='BG37_311' and len(tribe('DRAGON'))>=2:return 68,'Scale Dragons'
    if k=='BG33_817' and any('Shield' in m['flags'] for m in mine):return 59,'Buff shields'
    if k in ('BG28_168','BG28_169','BG31_881','BG34_272','BG34_990','BG35_922','BG35_951') and n>=3:
        return (68 if n>=6 else 45),'After playing minions'
    if k in ('BG37_890','BG37_891','BG37_892','BG37_893'):
        trait={'BG37_890':'Shield','BG37_891':'Taunt','BG37_892':'Reborn','BG37_893':'Windfury'}[k]
        group=[m for m in tribe('ELEMENTAL') if trait not in m['flags'] and (trait!='Taunt' or not engine(m))]
        return target(group,76) if group else target([m for m in mine if m not in tribe('ELEMENTAL')],47)
    if k in ('EBG_Spell_014','BG28_897','BG28_814','BG31_886','BG32_337','BG32_815','BG36_624','BG36_883','BG37_901','BG35_149'):
        return target(mine,55,lambda m:('Windfury' in m['flags'],'Shield' in m['flags'],strength(m)))
    if k in ('BG28_521','BG28_882','BG28_GIL_836','BG31_896') and n:
        return (76 if k=='BG31_896' else 49),'Discover now'
    if k=='BG28_573' and n>=5:return 52,'Before combat'
    if k=='BG37_894' and len(hand)<=6 and tribe('ELEMENTAL'):return 82,'Get 4 spells'

def power_plan(power,mine,turn,tier,gold,hand,offers):
    k=power['art']
    left=gold-power['price']
    if k=='TB_BaconShop_HP_020':return 72,'Choose a Secret'
    if k=='BG22_HERO_001p':return 72,'Choose an Element'
    if k=='BG22_HERO_000p':return 68,'Aim before combat'
    if k=='BG23_HERO_303p':return 80,'Guess for a Coin'
    if k=='TB_BaconShop_HP_024':
        group=[m for m in mine if 'Reborn' not in m['flags']]
        if group:return 82,'Reborn on #'+str(max(group,key=lambda m:('Deathrattle' in m['flags'],strength(m)))['pos'])
    if k in ('BG26_HERO_102p','BG26_HERO_102p2','TB_BaconShop_HP_018','TB_BaconShop_HP_702') and mine:
        m=max(mine,key=lambda x:('Windfury' in x['flags'],'Shield' in x['flags'],strength(x)))
        return (82 if not power['price'] else 52),'Buff #'+str(m['pos'])
    if k=='TB_BaconShop_HP_022' and turn>=3:
        group=[m for m in mine if 'battlecry' in m['text'].lower()]
        if group:return 78,'Battlecry #'+str(max(group,key=strength)['pos'])
    if k=='TB_BaconShop_HP_043' and turn>=4:return 38,'Before combat'
    if k=='TB_BaconShop_HP_027' and turn<=5:return 48,'Before combat'
    if k=='TB_BaconShop_HP_051' and sum(not m['tribes'] for m in mine)>=3:return 52,'Buff typeless minions'
    if k=='BG28_HERO_400p':return 91,'Roll for gold now'
    if k=='TB_BaconShop_HP_028' and tier<6 and left>=3:return 64,'Refresh before buying'
    if k=='BG25_HERO_103p':
        group=[m for m in mine if 'Deathrattle' in m['flags']]
        if group:return 88,'Use on #'+str(max(group,key=strength)['pos'])
    if k=='TB_BaconShop_HP_010':
        group=[m for m in mine if 'Shield' not in m['flags']]
        if group:return 81,'Shield #'+str(max(group,key=lambda m:m['atk'])['pos'])
    if len(hand)>=10:return
    if k=='TB_BaconShop_HP_102':
        counts=Counter(m['art'] for m in mine if not m['golden'])
        counts.update(hand)
        if any(v==2 and art in details and art in {m['art'] for m in mine} for art,v in counts.items()):
            return 98,'Complete a triple'
    if k=='BG20_HERO_103p' and len(hand)<=8:return 56,'Get Blood Gems'
    if k=='BG28_HERO_801p':return 53,'Get a Tavern spell'
    if k=='TB_BaconShop_HP_015' and tier>=4:return 61,'Discover a Mech'
    if k=='TB_BaconShop_HP_064' and tier>=4:return 61,'Discover a Dragon'
    if k=='BG22_HERO_007p2':return 60,'Discover a Naga'
    if k=='TB_BaconShop_HP_047':return 64,'Discover at this tier'
    if k=='TB_BaconShop_HP_074':return 66,'Dig before rolling'
    if k=='TB_BaconShop_HP_072':return 70 if power['price']<=1 else 46,'Get a Pirate'
    if k=='TB_BaconShop_HP_040' and offers and len(mine)<7:return 58,'Steal before rolling'
    if k=='TB_BaconShop_HP_053':return 55,'Before combat'
    if k=='TB_BaconShop_HP_103' and len(mine)<7:return 72,'Leave a board slot'
    if k=='BG21_HERO_010p' and turn>=2:return 59,'Scout before rolling'
    if k=='BG23_HERO_306p' and turn>=3:return 63,'Discover now'
    if k=='BG25_HERO_105p' and tier>=2:return 61,'Discover a Buddy'
    if k=='TB_BaconShop_HP_019' and turn<=6:return 44,'Before combat'

def recommend(board,me,card,mine,gold,turn,tier,previous=''):
    spells,powers,brann=actions(board,me,card)
    offers=read_shop(board,me,card)
    hand=hand_cards(board,me)
    pick=advise(mine,offers,gold,hand,brann)
    priority={'Triple':100,'Brann progress':86,'Pair':80,'Tribe synergy':74,'Board upgrade':72,'Board strength':60}.get(pick.get('reason'),0)
    if pick and len(mine)<3:priority=max(priority,77)
    for item in spells+powers:
        if item['price']>gold:continue
        if item['kind']=='spell':
            if len(hand)>=10:continue
            plan=spell_plan(item,mine,offers,turn,hand)
        else:plan=power_plan(item,mine,turn,tier,gold,hand,offers)
        if not plan:continue
        score,reason=plan
        if score>priority:
            priority=score
            pick=dict(buy=item,reason=reason)
            if '#' in reason:
                slot=int(reason.split('#')[-1])
                pick['target']=next(m for m in mine if m['pos']==slot)
    costs,frozen=tavern_buttons(board,me,tier)
    return tavern_plan(pick,mine,offers,spells,hand,gold,turn,tier,costs,frozen,previous)

def tavern_buttons(board,me,tier):
    costs={}
    frozen=False
    for e,u in board.units.items():
        if u.get('ZONE')!='PLAY':continue
        if u.get('CONTROLLER')!=me:
            if u.get('HAS_DRAG_TO_BUY')=='1' and u.get('FROZEN')=='1':frozen=True
            continue
        if u.get('CARDTYPE')!='GAME_MODE_BUTTON' or u.get('EXHAUSTED')=='1':continue
        key=board.ids.get(e,'')
        if 'Reroll_Button' in key:action='roll'
        elif 'LockAll_Button' in key:action='freeze'
        elif 'TechUp' in key and int(u.get('TECH_LEVEL',0))==tier+1:action='level'
        else:continue
        raw=u.get('COST','0' if action=='freeze' else '')
        if raw.isdigit():costs[action]=int(raw)
    return costs,frozen

def tavern_plan(pick,mine,offers,spells,hand,gold,turn,tier,costs,frozen,previous):
    """Compare the next purchase with leveling or saving the current shop."""
    if not offers and not spells:return pick
    def action(name,reason,target=None):
        return dict(action=name,price=costs[name],reason=reason,target=target)
    copies=Counter(m['art'] for m in mine if not m['golden'])
    copies.update(hand)
    triples=[m for m in offers if not m['golden'] and copies[m['art']]==2]
    if pick.get('reason')=='Triple':return pick
    def save(target,reason):
        if not frozen and costs.get('freeze',999)<=gold:return action('freeze',reason,target)
        return pick
    if frozen and pick.get('buy',{}).get('art')=='TB_BaconShop_HP_028':return {}
    if triples and all(m['price']>gold for m in triples):
        if pick and pick['buy'].get('kind')=='power' and pick['buy']['art']=='BG28_HERO_400p':return pick
        return save(triples[0],'Complete a triple next turn')
    price=costs.get('level')
    if price is not None and price<=gold and 1<=tier<6 and not triples:
        left=gold-price
        on_curve=turn >= (2,5,7,9,11)[tier-1]
        ready=len(mine)>=(1,3,5,6,7)[tier-1]
        reserve=left>=3 or (tier==1 and turn==2) or (previous=='Win' and len(mine)==7)
        if (price==0 or (on_curve and ready and reserve)) and pick.get('reason') not in ('Pair','Brann progress'):
            return action('level',f'Tier {tier+1} · {left}g left')
    if pick or frozen:return pick
    # Keep premium pairs or a clear upgrade when the current gold falls short.
    pairs=[m for m in offers if not m['golden'] and copies[m['art']]==1 and m['price']>gold]
    if pairs and len(mine)<7:
        return save(max(pairs,key=strength),'Save a pair for next turn')
    if offers and mine and gold<3:
        future=advise(mine,offers,3,hand)
        if future and future['buy']['price']>gold and future['reason'] in ('Board upgrade','Tribe synergy','Pair'):
            return save(future['buy'],'Save for next turn')
    roll=costs.get('roll')
    if roll is not None and gold>=roll and len(hand)<10 and tier>0:
        left=gold-roll
        if roll==0 or left>=3 or left==0:
            return action('roll','Free refresh' if roll==0 else 'Look for a freeze' if left==0 else f'{left}g left to spend')
    return {}
