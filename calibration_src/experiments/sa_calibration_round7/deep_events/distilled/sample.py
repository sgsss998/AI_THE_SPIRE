from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from ... import physical_campaigns as base
from ...grids.verify import step
from ...bonfire_colorless.verify import keys
from ...ordinary_pairs.boundaries import physical
HERE=Path(__file__).resolve().parent
SEED=7649399104861861797
INPUT=HERE.parents[1]/'development_pairs/remaining'/f'{SEED}.json'
def compact(e,f):
    v=f.state.vector;names=e._source._backend.CARD_IDS
    order=e._raw.hand_order
    hand_layout=None
    if order.active:
        original=physical(e,f)['hand'];hand_layout=dict(remaining=[[names[original[k][0]-1],original[k][1]] for k in order.remaining],selected=[[names[original[k][0]-1],original[k][1]] for k in order.selected])
    return dict(layout=hand_layout,page=f.page,floor=int(v[3]),hp=int(v[0]),max=int(v[1]),gold=int(v[2]),room=int(v[8]),head=v[:32],hand=[names[int(v[1253+6*i])-1] for i in range(10) if v[1253+6*i]],offers=[(int(v[322+6*j]),int(v[323+6*j])) for j in range(60) if v[322+6*j]],
           allowed=keys(f),gaps=f.action_gaps,op=[(b.policy_id,b.simulator_id,b.operation) for b in e._raw.bindings],
           enemies=[list(v[993+i*52:1000+i*52]) for i in range(5) if v[993+i*52]],floor_type=int(v[6]),energy=int(v[901]),turn=int(v[902]))
def at(module=base,limit=None):
    r=read(INPUT);e=module.make_engine();s=module.make_session(e);f=s.reset(SEED);rows=[]
    for i,a in enumerate(r['actions'][:limit]):
        rows.append(dict(aid=a,prior=compact(e,f)));f=step(s,f,a)
    return e,s,f,rows
if __name__=='__main__':
    e,s,f,rows=at();w=physical(e,f);b=e._raw
    write(HERE/'ORIGIN.json',dict(prior=rows,after=compact(e,f),witness=w,options=[dict(slot=r['slot'],kind=r['kind_name'],ref=str(r['source_ref']),name=str(r.get('card_identity'))) for r in b.choice_metadata['choices']]))
    for n,r in enumerate(rows):v=r['prior'];print(n+1,r['aid'],v['page'],v['floor'],v['hp'],v['gold'],v['turn'],v['hand'],v['offers'][:4])
    print(w['actor'],w['selection'],w['raw_rights'])
