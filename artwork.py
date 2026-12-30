"""Optional offline artwork for the current Battlegrounds pool."""
import concurrent.futures,re,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
def fetch(key):
    dest=root/'art'/(key+'.jpg')
    if dest.exists():return True
    if not re.fullmatch(r'[A-Za-z0-9_]+',key):return False
    result=subprocess.run(['curl','-fs','--max-time','12','https://art.hearthstonejson.com/v1/256x/'+key+'.jpg'],capture_output=True)
    if result.returncode or not result.stdout.startswith(b'\xff\xd8'):return False
    dest.write_bytes(result.stdout)
    return True
def portrait_ids():
    from catalog_path import cards as load_cards
    cards=load_cards()
    pool=[c['id'] for c in cards if c.get('type')=='MINION' and not c.get('battlegroundsNormalDbfId') and (c.get('isBattlegroundsPoolMinion') or c.get('battlegroundsTimewarpCard') or '_Giant_' in c['id'])]
    pool.extend(c['id'] for c in cards if c.get('isBattlegroundsPoolSpell') or
                (c.get('set')=='BATTLEGROUNDS' and c.get('type')=='HERO_POWER' and 'Passive' not in c.get('text','')))
    pool.extend(c['id'] for c in cards if c.get('type')=='HERO' and
                (c.get('battlegroundsHero') or c.get('battlegroundsSkinParentId')))
    return sorted(set(k for k in pool if re.fullmatch(r'[a-zA-Z0-9_]{1,100}',k)))

if __name__=='__main__':
    (root/'art').mkdir(exist_ok=True)
    pool=portrait_ids()
    with concurrent.futures.ThreadPoolExecutor(2) as workers:
        missing=[k for k,ok in zip(pool,workers.map(fetch,pool)) if not ok]
        print(len(pool),len(missing),'missing',missing[:6])
