"""Recreate each registered Wheel spin from its original pools and both random streams."""
import argparse
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ..following_combat.capture import replay,step,legal
from ..registered_reward_bottles.source import HERE as CASES, OLD, loot
from ..registered_family_candidate import edition,campaign
from ..reward_cohort import original as existing
from ..registered_bowl_following.retail import replace

HERE=Path(__file__).resolve().parent

def position(i):
    case=campaign.files.read(CASES/'cases'/f'{i:04}.json')
    path=next((OLD/'cohort'/case['sig']).glob(f'*/routes/{i:04}.json.gz'))
    assert campaign.files.sha(path)==case['route']
    with gzip.open(path,'rt') as source: row=json.load(source)['row']
    acts=row['actions'][:case['step']]
    e,s,f=replay(edition,case['job'],acts[:-2])
    v=f.state.vector
    assert v[9]==existing.WHEEL and f.page=='DELEGATED'
    before=existing.observer().audit(e._source._env)
    f=step(s,f,acts[-2]); f=step(s,f,acts[-1])
    assert legal(f)==[171] and e._raw.packet_sha256==case['raw']
    cfg=case['cfg'];rid=int(cfg['physical'][0][1]); names,_=core_pools()
    plan=dict(seed=cfg['seed'],stats=cfg['stats'],keys=cfg['stats'][12:15],deck=cfg['deck'],
              belt=cfg['belt'],held=cfg['held'],chest=False,physical=['RELIC'],offers=[],
              pools={k:[names[loot.REL[n]] for n in before[k]] for k in ('common','uncommon','rare')},
              misc=existing.words(before['all_rng'][6]),relic=existing.words(before['all_rng'][11]))
    return case,plan,names[loot.REL[rid]]

def run(i,branch):
    case,plan,expect=position(i)
    plan['action']='RELIC' if branch=='claim' else 'LEAVE'
    code=(existing.HERE/'peer.py').read_text()
    code=replace(code,"idx=kinds.index(command)\n                state['sent']='choose '+str(idx)",
                 "state['sent']='proceed' if command=='LEAVE' else 'choose '+str(kinds.index(command))")
    code=replace(code,"                if command=='RELIC' and len(state['relics'])",
                 "                if command=='LEAVE' and state['screen']!='MAP':\n"
                 "                    if state['screen']=='EVENT' and state['options']==['leave'] and 'choose' in commands and len(events)==3:\n"
                 "                        events.append(dict(state,sent='choose 0'))\n"
                 "                        print('choose 0',flush=True)\n"
                 "                    continue\n                if command=='RELIC' and len(state['relics'])")
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dspire.r7.relicOffer='+str(root/'start')]
    with TemporaryDirectory() as temp:
        peer=Path(temp)/'peer.py';peer.write_text(code)
        out=existing.live.run(case['job']['seed'],f'wheel-prize-{i}-{branch}',[existing.HERE/'RelicOffer.java'],peer,prepare)
    a,b=out['rows']; assert a['rows'][0]['relic']['id']==expect and a['deck']==plan['deck']
    assert (a['hp'],a['gold'],a['floor'])==(b['hp'],b['gold'],b['floor']) and a['deck']==b['deck'] and a['keys']==b['keys']
    if branch=='claim':
        assert b['relics'][:-1]==a['relics'] and b['relics'][-1][0]==expect
    else:
        mid=out['events'][3]
        assert mid['screen']=='EVENT' and mid['options']==['leave']
        assert all(a[k]==mid[k]==b[k] for k in ('hp','gold','floor','deck','keys','relics','belt'))
    out.update(index=i,branch=branch,registered=case['route'],plan=plan,generated_item=expect)
    campaign.files.write(HERE/f'RETAIL_{i}_{branch}.json',out)
    print(i,branch,expect,b['relics'][-1],len(a['belt']),len(b['belt']),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('index',type=int);p.add_argument('branches',nargs='+',choices=('claim','leave'))
    a=p.parse_args()
    for branch in a.branches:run(a.index,branch)
