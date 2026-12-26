from pathlib import Path
import gzip
import hashlib
import json
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
HERE=Path(__file__).resolve().parent


def read(path):
    capture=json.load(gzip.open(path));assert capture['status']=='settled'
    result=[]
    for row in capture['rows']:
        g=row['snapshot']['game_state'];screen=g['screen_state']
        result.append(dict(cmd=row['command'],page=g['screen_type'],gold=g['gold'],hp=g['current_hp'],
             powers=[(r['id'],r['counter']) for r in g['relics']],deck=[(c['id'],c['upgrades']) for c in g['deck']],
             belt=[p['id'] for p in g['potions']],rows=screen.get('rewards',[]),cards=[(c['id'],c['upgrades']) for c in screen.get('cards',[])]))
    return result


def run():
    assert hashlib.sha256(JAR.read_bytes()).hexdigest()==RETAIL
    n=read(HERE/'ORIGINAL.json.gz');s=read(HERE/'ORIGINAL_SOZU.json.gz')
    kinds=lambda c:[r['reward_type'] for r in c['rows']]
    assert len(n)==7 and n[0]['cmd']=='choose 1' and n[1]['cmd']=='play 1'
    assert kinds(n[2])==['GOLD','RELIC','CARD'] and n[2]['rows'][1]['relic']['id']=='Red Mask'
    assert n[2]['cmd']=='choose 1' and n[3]['powers']==n[2]['powers']+[('Red Mask',-1)] and kinds(n[3])==['GOLD','CARD']
    assert n[3]['gold']==99 and n[3]['cmd']=='choose 0' and n[4]['gold']==99+n[2]['rows'][0]['gold']==133
    assert n[4]['cmd']=='choose 0' and n[5]['cmd']=='choose 1' and n[-1]['deck']==n[2]['deck']+[n[5]['cards'][1]]
    assert all(n[2]['hp']==r['hp'] for r in n[2:]) and kinds(n[-1])==[]
    assert len(s)==5 and kinds(s[2])==['GOLD','RELIC','POTION','CARD'] and s[2]['cmd']=='choose 2'
    assert s[2]['belt']==s[3]['belt']==['Potion Slot','Potion Slot'] and kinds(s[3])==['GOLD','RELIC','CARD']
    assert s[3]['cmd']=='proceed' and s[4]['page']=='MAP' and all(s[2][k]==s[4][k] for k in ('powers','deck','belt','gold','hp'))
    methods=dump(('events.city.MaskedBandits#buttonEffect','rooms.AbstractRoom#addPotionToRewards','relics.RedMask#atBattleStart'))
    event=next(iter(next(m for k,m in methods.items() if k.endswith('MaskedBandits')).values()))
    assert any('BIPUSH 25' in l for l in event) and any('BIPUSH 35' in l for l in event) and any('RedMask.<init>' in l for l in event)
    result=dict(jar=RETAIL,sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.glob('ORIGINAL*.gz')},game_decisions=10,
                baseline=n,sozu=s,methods=methods)
    (HERE/'ORIGINAL_CHECK.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
