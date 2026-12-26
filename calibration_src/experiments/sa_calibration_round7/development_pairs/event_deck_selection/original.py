"""Drive a reconstructed retained room in an offscreen unmodified retail event with real UUIDs."""
from ..campfire_inventory.original import setup as registered
from ..reward_cohort.original import relic_class
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..matching_inventory.retail import classes
setup=bind(registered,relic_class=lambda name:classes("relics")["sneckoskull"] if name=="SNECKO_SKULL" else relic_class(name))
from . import live
from .survey import HERE,CASES,campaign
import json
EVENTS={'LIVING_WALL':'exordium.LivingWall','WING_STATUE':'exordium.GoldenWing','PURIFIER':'shrines.PurificationShrine'}

def run(i,slot,extra='none'):
    row,cfg=setup(i)
    s=campaign.read(HERE/'samples'/f'{i}.json')
    label=row['original_problem']['before']['event']
    cfg.update(refs=s['refs'][1:],rng=list(map(str,s['rng'])),event=EVENTS[label])
    target=next((j for j,(_,_,pos) in enumerate(s['rows']) if s['deck'][pos][0] in ('Regret','Decay') and (i in (3629,7346,7593))),2)
    drinks=[]
    if extra!='none':
        physical=int(extra[-1]);cmd=extra[:-1]
        drinks=['potion '+cmd+' '+str(physical)]
    script=['option'+str(slot)]+(['option0'] if label=='WING_STATUE' else [])+['slot1','undo','slot'+str(target),*drinks,'confirm']
    pos=s['rows'][target][2]
    curse=s['deck'][pos][0] in ('Regret','Injury','Shame','Parasite','Normality','Doubt','Writhe','Pain','Decay','Clumsy')
    charm=next((n for name,n in cfg['held'] if name=='Omamori'),0)
    transform=label=='LIVING_WALL' and slot==1
    upgrade=label=='LIVING_WALL' and slot==2
    cfg['final_count']=len(cfg['deck']) if upgrade or transform and not (curse and charm>1) else len(cfg['deck'])-1
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,script=script,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan')]
    out=live.run(row['job']['seed'],f'deckevent-{i}-{slot}-{extra}',[HERE/'EventPosition.java'],HERE/'peer.py',prepare)
    start,stop=out['rows'][0],out['rows'][-1]
    assert len(stop['deck'])==cfg['final_count']
    assert [r['target'] for r in out['rows'][:-1]]==script and [c[1:] for c in start['deck']]==cfg['deck']
    before=[c[0] for c in start['deck']];after=[c[0] for c in stop['deck']]
    selected=next(r['chosen_position'] for r in out['rows'] if r.get('target')=='slot'+str(target))
    if label=='LIVING_WALL' and slot==2:
        assert before==after and stop['deck'][selected][2]==start['deck'][selected][2]+1
    else:
        assert [c for j,c in enumerate(before) if j!=selected]==[c for c in after if c in before]
    if transform and cfg['final_count']==len(before):assert len([uid for uid in after if uid not in before])==1
    out.update(event=label,option=slot,index=i,selected=selected,case=campaign.sha(CASES/f'{i}.json'),inputs=cfg)
    campaign.write(HERE/f'RETAIL_{i}_{slot}_{extra}.json',out)
    print(i,slot,extra,stop['deck'][-1][1:],flush=True)
if __name__=='__main__':
    import sys
    for spec in sys.argv[1:]:
        i,slot,extra=spec.split('/');run(int(i),int(slot),extra)
