"""Recreate each registered inventory in the retail game and drive its real campfire controls."""
from pathlib import Path
from types import SimpleNamespace
import json,time
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ... import campaign,panache_relics_and_encounters as edition
from ...shop_range.followup import effects
from ..permanent_grids.capture import HERE as CASES
from ..reward_cohort.original import relic_class
from ..discovery_mechanics import live,survey
HERE=Path(__file__).resolve().parent

def retail_relic(name):
    aliases={'WHITE_BEAST_STATUE':'WhiteBeast','SNECKO_SKULL':'SneckoSkull'}
    return aliases[name] if name in aliases else relic_class(name)

def setup(i):
    r=campaign.read(CASES/'cases'/f'{i}.json')
    src=r['before'];job=r['job']
    engine=edition.make_engine(process_words=job['process_rng']['initial_words'],purchase_sound=job['process_rng']['shop_pitch'])
    card_ids=engine._source._backend.CARD_IDS
    pots={survey.POT[x['wire']]:x['id'] for x in effects.POOL if x['wire'] in survey.POT}
    return r,dict(seed=str(job['seed']),stats=src['resources'],keys=src['keys'],held=[[retail_relic(name),n] for name,n in src['relics']],
                  deck=[[card_ids[c-1],u] for c,u in src['deck']],belt=[pots[p] if p else None for p in src['belt']])

def run(i,command):
    row,cfg=setup(i)
    if command in ('fruit','fruitback'):
        cfg['belt'][0]='Fruit Juice'
    slot=next((j for j,p in enumerate(cfg['belt']) if p),None)
    script=['smith','back','smith','slot1','undo','slot2']
    if slot is not None:
        script.append('potion '+('use' if command=='fruit' else command)+' '+str(slot))
    script.append('confirm')
    if command=='fruitback':
        script=['smith','potion use 0','back','smith','slot1','undo','slot2','confirm']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,script=script,display=display)))
        return ['-Dspire.r7.rest='+str(root/'plan')]
    # Give the desktop game up to 384 real seconds to load while the background replay suite is busy.
    # This only changes the outer process watchdog. The original game's frame clock is unchanged.
    watchdog=SimpleNamespace(monotonic=lambda:time.monotonic()/3,sleep=time.sleep)
    launch=_local_dependencies(live.run,time=watchdog)
    out=launch(row['job']['seed'],f'smith-belt-{i}-{command}',[HERE/'RestPosition.java'],HERE/'peer.py',prepare)
    initial,final=out['rows'][0],out['rows'][-1]
    assert [r['target'] for r in out['rows'][:-1]]==script
    assert [c[1:] for c in initial['deck']]==cfg['deck']
    assert [initial['hp'],initial['max_hp'],initial['gold']]==cfg['stats'][:3]
    before,after=initial['deck'],final['deck']
    assert [c[0] for c in before]==[c[0] for c in after]
    changed=[j for j in range(len(before)) if before[j]!=after[j]]
    expected=next(r['chosen_position'] for r in out['rows'] if r.get('target')=='slot2')
    assert changed==[expected] and before[expected][1]==after[expected][1] and before[expected][2]+1==after[expected][2]
    assert initial['relics']==final['relics']
    if command in ('fruit','fruitback'):
        assert initial['belt'][slot][1] and final['belt'][slot][0]=='Potion Slot'
        gain=10 if any(r[0]=='SacredBark' for r in initial['relics']) else 5
        assert final['max_hp']==initial['max_hp']+gain and final['hp']==initial['hp']+gain
        if command=='fruitback':
            reopened=out['rows'][3]
            assert reopened['screen']=='REST' and reopened['belt']==final['belt'] and reopened['hp']==final['hp']
    elif slot is not None:
        assert all(not potion[1] and potion[2] for potion in initial['belt'] if potion[0]!='Potion Slot')
        assert final['belt'][slot][0]=='Potion Slot' and initial['belt'][:slot]+initial['belt'][slot+1:]==final['belt'][:slot]+final['belt'][slot+1:]
        assert all(final[key]==initial[key] for key in ('hp','max_hp','gold'))
    else:
        assert final['belt']==initial['belt']
        assert all(final[key]==initial[key] for key in ('hp','max_hp','gold'))
    out.update(job=row['job'],case=campaign.sha(CASES/'cases'/f'{i}.json'),initial=cfg,
               physical_upgraded_position=expected,script=script)
    campaign.write(HERE/f'RETAIL_{i}_{command}.json',out)
    print(i,command,len(out['rows'][1]['shown']),expected,final['belt'],flush=True)
if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        i,cmd=arg.split('/')
        run(int(i),cmd)
