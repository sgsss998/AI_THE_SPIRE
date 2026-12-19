from . import edition,trigger
from ..following_combat.capture import step
from ... import campaign
from .session import discard

def capture(r):
    job = r['job']
    cfg = job['process_rng']
    engine = edition.make_engine(process_words=cfg['initial_words'], purchase_sound=cfg['shop_pitch'])
    observations = []
    engine._observed_discard_shuffle = observations.append
    session = edition.make_session(engine)
    frame = session.reset(job['seed'])
    for idx, action in enumerate(r['inputs']):
        begin = len(observations)
        frame = step(session, frame, action)
        for point in observations[begin:]:
            point.update(input_number=idx+1, legal=[a for a,ok in enumerate(frame.supported_actions) if ok],
                         gaps=list(frame.action_gaps))
    assert any(0<z['draw_before']<4 and z['verified'] for z in observations)
    return dict(seed=job['seed'],label=r['label'],observations=observations)
if __name__=='__main__':
    import sys
    rows=[trigger.campaign.read(trigger.HERE/f'OUT-{label}.json') for label in sys.argv[1:]]
    for row in rows:
        result=capture(row)
        campaign.write(trigger.HERE/f"RNG-{row['label']}.json",result)
        print(result['seed'],[(o['input_number'],o['draw_before'],o['verified']) for o in result['observations']])
