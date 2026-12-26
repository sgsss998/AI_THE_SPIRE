"""Restore a registered original event and follow the physical UUIDs through its own transform code."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from ... import campaign
from ..campfire_inventory.original import retail_relic
from ..discovery_boundaries.smith import references
from ..event_deck_selection import live,original as deck_events
from ..following_combat.capture import replay,step
from ..registered_family_candidate import edition
from ...shop_range.followup.effects import reader

HERE=Path(__file__).resolve().parent
CASES=HERE.parent/'registered_grid_origins'
EVENTS={'AUGMENTER':'city.DrugDealer','TRANSMORGRIFIER':'shrines.Transmogrifier'}
IDS=(4303,4900,5030,5199,5500,6997,7408)
def setup(i):
    case=campaign.read(CASES/f'CASE_{i}.json');job=case['job']
    e,s,f=replay(edition,job,case['prefix'][:-1]);data=case['before'];v=f.state.vector
    assert f.engine_steps==e._raw.engine_steps and data['packet']==e._raw.packet_sha256
    menu=step(s,f,case['prefix'][-1])
    rng=reader().streams(e._source._env)[1]
    kind=next(x['source'] for x in campaign.read(CASES/'SURVEY.json')['rows'] if x['index']==i)
    def relic(name):
        return 'MealTicket' if name=='MEAL_TICKET' else retail_relic(name)
    cfg=dict(seed=str(job['seed']),stats=list(map(int,data['resources'][:6])),keys=list(map(int,v[12:15])),
             held=[[relic(k),n] for k,n in data['relics']],belt=data['belt'],deck=data['deck'],
             event=EVENTS[kind],kind=kind,option=case['prefix'][-1]-110,
             refs=list(map(int,references(menu,e).state.vector[3115:3118])),rng=list(map(str,rng)))
    return case,cfg

def run(task):
    i,mode=task;case,cfg=setup(i);n=2 if cfg['kind']=='AUGMENTER' else 1
    slots=[j for j,(name,up) in enumerate(cfg['deck']) if name=='Strike_G' and j+1 not in cfg['refs']]
    curse=[j for j,(name,up) in enumerate(cfg['deck']) if name in ('Regret','Pain','Writhe')]
    pair=(slots[1],slots[0]) if mode=='duplicate' else ((curse or slots)[-1],slots[1])
    cfg.update(pos=list(pair[:n]),discard=next((i for i,p in enumerate(cfg['belt']) if p),None) if mode=='discard' else None)
    if mode=='reverse':cfg['pos'].reverse()
    if mode.startswith('at-'):
        cfg['pos']=list(map(int,mode[3:].split('-')))
        assert len(set(cfg['pos']))==len(cfg['pos'])==n
    charm=max(0,next((counter-1 for name,counter in cfg['held'] if name=='Omamori'),0))
    cfg['final_size']=len(cfg['deck'])-min(charm,sum(pos in curse for pos in cfg['pos']))
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.transform.watch='+str(root/'transforms'),'-Dr7.transform.floor='+str(cfg['stats'][3])]
    native=live.run(case['job']['seed'],f'actual-transform-{i}-{mode}',
                    [deck_events.HERE/'EventPosition.java',HERE/'TransformWatch.java'],HERE/'peer.py',prepare)
    before=native['rows'][0]['deck'];after=native['rows'][-1]['deck'];picked=[before[j][0] for j in cfg['pos']]
    records=native['trace']
    assert [x['uuid'] for x in records if x['phase']=='before']==picked
    assert all(x['uses_misc_rng'] for x in records) and len(records)==2*n
    assert len(after)==cfg['final_size'] and len({x[0] for x in after})==len(after)
    assert list(map(int,records[0]['rng']))==list(map(int,cfg['rng']))
    assert all(x['phase']==('after' if j%2 else 'before') and x['uuid']==picked[j//2] for j,x in enumerate(records))
    assert [x for x in after if x[0] in {c[0] for c in before}]==[x for x in before if x[0] not in picked]
    native.update(index=i,mode=mode,inputs=cfg,source_case=campaign.sha(CASES/f'CASE_{i}.json'),picked=picked,added=[x for x in after if x[0] not in {c[0] for c in before}])
    campaign.write(HERE/f'ORIGINAL_{i}_{mode}.json',native);print(i,mode,len(native['rows']),[c[1:] for c in native['added']],flush=True)
if __name__=='__main__':
    import sys
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(run,[(int(s.split('/')[0]),s.split('/')[1]) for s in sys.argv[1:]]))
