"""Keep later unrelated or partially-selected stops alongside the registered kills."""
from .baseline import HERE,campaign,cohort
from . import edition,session
from ..following_combat.capture import replay
def run():
    out=[]
    for path in (HERE/'routes').glob('*.json'):
        row=campaign.read(path);end=row['after']
        if end['reason']=='loss':continue
        e,s,f=replay(edition,row['job'],row['inputs']);v=f.state.vector
        if f.page=='DELEGATED' and v[7]==1:
            snap=cohort.survey.state(e,f);order=e._raw.hand_order
            data=dict(actors=snap['rows']['rows'],native=snap['rows'],hand=[v for v in dir(order) if not v.startswith('_')],
                      selected=list(order.selected) if order else None,task=dict(e._raw.choice_metadata['selection']),lower=[i for i,on in enumerate(e._raw.backend_mask) if on])
        else:data=dict(scene=v[3:10])
        raw=dict(index=row['i'],seed=row['job']['seed'],old_steps=row['old_steps'],new_steps=len(row['inputs']),oldfloor=campaign.read(HERE/'cases'/f"{row['i']}.json")['floor'],end_floor=end['floor'],page=f.page,gaps=f.action_gaps,data=data)
        out.append(raw);print('endpoint',row['i'],end['floor'],f.action_gaps,[(m['id'],m['hp']) for m in data.get('actors',[])],data.get('selected'),flush=True)
    campaign.write(HERE/'FOLLOWING.json',out)
