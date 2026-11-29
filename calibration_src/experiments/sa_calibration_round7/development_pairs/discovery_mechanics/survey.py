"""Replay registered failing development jobs on the current model and keep physical menus at the first stop."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from ... import campaign, process_room_and_chest as current
from ...late_shops.courier.training import campaign as runner
from ...wall.verify import legal, step
from ...shop_range.audit import REL, POT

HERE=Path(__file__).parent
HISTORY=HERE.parent/'process-recheck-v57-6000-v73'


def capture(item):
    index, family = item
    original=campaign.read(HISTORY/f'{index}.json')
    job=original['job']
    process=job['process_rng']
    _,encoded=runner.worker(job,current.__name__,2000)
    row=json.loads(encoded)
    engine=current.make_engine(process_words=process['initial_words'],purchase_sound=process['shop_pitch'])
    session=current.make_session(engine)
    frame=session.reset(job['seed'])
    for action in row['actions']:
        frame=step(session,frame,action)
    v=frame.state.vector
    raw=engine._raw
    holder=engine._inner.delegate._reward
    record=dict(job=job,version=current.interface_signature().state_sha256,
                family=family,previous=original['after'],outcome=row['reason'],cause=row['cause'],
                repeat=row['determinism'],actions=row['actions'],trace=row['trace_sha256'],
                page=frame.page,gaps=frame.action_gaps,legal=legal(frame),floor=v[3],
                relics=[[REL.get(int(v[k])),int(v[k+1])] for k in range(32,112,2) if v[k]],
                belt=[POT.get(int(z)) for z in v[17:17+int(v[16])]],
                menu=[list(v[k:k+6]) for k in range(322,706,6) if v[k]],
                physical_menu=[list(raw.raw_base[k:k+6]) for k in range(322,706,6) if raw.raw_base[k]],
                owner=type(holder).__qualname__,scene=list(v[3:10]),first=row.get('first_issue'))
    campaign.write(HERE/f'{index}.json',record)
    print(index, family, row['reason'], row['engine_floor'],record['owner'],record['relics'],flush=True)


def main():
    cli=ArgumentParser()
    cli.add_argument('--workers',type=int,default=2)
    args=cli.parse_args()
    jobs=[]
    for f in sorted(HISTORY.glob('[0-9]*.json'),key=lambda v:int(v.stem)):
        row=campaign.read(f)['after']
        reasons=' '.join(row.get('cause') or [])
        if 'Changed burning elite reward row' in reasons:
            family='burning'
        elif 'matchSeen.public_grid' in reasons:
            family='matching'
        else:
            continue
        if not (HERE/f.name).exists():
            jobs.append((int(f.stem),family))
    jobs.sort(key=lambda x:x[1])
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(capture,jobs))


if __name__=='__main__':
    main()
