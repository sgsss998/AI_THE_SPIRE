"""Rebuild the terminal physical list on random04 and reject stale or misidentified inputs."""
from copy import deepcopy
from dataclasses import replace
from argparse import ArgumentParser
from importlib import import_module
from .. import campaign
from ..wall.verify import step
from . import session as slime,ending

def run(edition):
    root=campaign.HERE/'background_native/development/random04'
    source=campaign.read(root/'replays/typed-v61/COMPARISON.json')
    old=import_module('experiments.sa_calibration_round7.timed_discards')
    new=import_module(edition)
    engines=[mod.make_engine() for mod in (old,new)]
    sessions=[mod.make_session(e) for mod,e in zip((old,new),engines)]
    frames=[s.reset(source['seed']) for s in sessions]
    for row in source['rows']:
        previous=frames
        mark=getattr(engines[0],'_r7_following_split',None)
        for aid in ([row['public_action']] if row['status']=='executed' else [])+[x[1] for x in row.get('incidental_actions',[])]:
            frames=[step(s,f,aid) for s,f in zip(sessions,frames)]
    assert row['index']==318 and all(f.done for f in frames)
    old_frame,new_frame=frames
    witness=slime.ordinary.r3.ordinary.observer().inspect(engines[0]._source._env)
    rows=ending.terminal_rows(previous[0],old_frame,mark,witness)
    assert rows and rows==tuple(slime.boss.ROWS(new_frame.state.vector)) and new_frame.state.vector[1770]==5
    assert old_frame.state.vector[1770]==4 and not any(new_frame.supported_actions)
    corrupt=deepcopy(witness)
    corrupt['rows'][2]['id']='SPIKE_SLIME_M'
    invalid_order=dict(witness,physical_order=[0,-1,2,-1,1])
    mutations={'wrong_actor':(mark,corrupt),'other_floor':(replace(mark,floor=mark.floor+1),witness),
        'swapped_positions':(mark,invalid_order),'wrong_parent':(replace(mark,parent=mark.boss),witness)}
    assert all(ending.terminal_rows(previous[0],old_frame,m,w) is None for m,w in mutations.values())
    campaign.write(campaign.HERE/'split_objects/TERMINAL.json',dict(seed=source['seed'],index=318,old_count=4,
        native_count=5,geometry=witness['physical_order'],rows=[r[:10] for r in rows],mutations=sorted(mutations),
        report=campaign.sha(root/'replays/typed-v61/COMPARISON.json')))

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('edition');run(p.parse_args().edition)
