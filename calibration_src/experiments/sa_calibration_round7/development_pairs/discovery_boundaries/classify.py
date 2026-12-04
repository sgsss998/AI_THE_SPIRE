from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from ... import campaign, process_room_and_chest as baseline
from ...late_shops.courier.training import campaign as run,geometry
from ...bonfire_colorless.mixed import physical
from ..following_combat.capture import replay,step
from ...wall.verify import legal
HERE=Path(__file__).parent
SOURCE=HERE.parent/'process-recheck-v57-6000-v73'

def sample(i):
    record=campaign.read(SOURCE/f'{i}.json');j=record['job'];c=j['process_rng']
    kwargs=dict(process_words=c['initial_words'],purchase_sound=c['shop_pitch'])
    with geometry.using(baseline.interface_signature()):
        row=run.trial(j['seed'],j['strategy'],1400,runtime=baseline,verify_repeat=False,engine_config=kwargs)
    acts=row['actions']
    first=row.get('first_partial')
    if first:
        limit=first['step'];e,s,f=replay(baseline,j,acts[:max(0,limit-1)]);initial=physical(e,f)
        if limit:f=step(s,f,acts[limit-1])
        landing=physical(e,f);task=e._raw.choice_metadata['selection']
        case=dict(index=i,job=j,reason=row['reason'],floor=row['engine_floor'],old_partial=record['after']['first_partial'],
                  actions=acts[:limit],before=initial,after=landing,selection=dict(task))
    else:case=dict(index=i,job=j,reason=row['reason'],floor=row['engine_floor'],clean=True)
    campaign.write(HERE/f'case-{i}.json',case)
    print(i,case['reason'],case.get('before',{}).get('event'),case.get('selection'),case.get('after',{}).get('belt'),str(case.get('after',{}).get('slots'))[:95],flush=True)

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('indices',type=int,nargs='+');args=p.parse_args()
    for i in args.indices:sample(i)
