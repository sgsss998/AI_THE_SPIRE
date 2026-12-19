"""Check every physical Cleric removal and the original preview cancellation against the exact deck."""
from types import SimpleNamespace
from ... import process_event_and_retain as base
from ...wall.verify import legal,step
from . import survey,cleric


def engine(**kw):
    return cleric.install(base.make_engine(**kw))


def opening(row):
    e,s,f=survey.session(row['process'],row['seed'],SimpleNamespace(make_engine=engine,make_session=base.make_session))
    for a in row['actions']:
        f=step(s,f,a)
    return e,s,f


def run():
    row=next(x for x in survey.campaign.read(survey.HERE/'ROUTES.json') if x['seed']==2000020)
    real=survey.campaign.read(survey.HERE/'CLERIC_ORIGINAL.json')
    assert real['seed']==row['seed'] and not real['fixture'] and real['status']=='settled'
    grid,preview,again,confirmed,leave,final=real['grids']
    assert 'cancel' in preview['commands'] and 'confirm' in preview['commands'] and grid['shown']==again['shown']
    rows=[]
    for index in range(len(grid['shown'])):
        e,s,start=opening(row)
        assert start.policy_mask==start.supported_actions and legal(start)==list(range(110,122))
        remove=e._removal
        location=remove.positions[index]
        ids=e._source._backend.CARD_IDS
        shown=[(ids[int(start.state.vector[323+6*j])-1],int(start.state.vector[324+6*j])) for j in range(12)]
        assert shown==[(c[1],c[2]) for c in grid['shown']]
        before=e._raw.raw_base
        preview_frame=step(s,start,110+index)
        assert preview_frame.policy_mask==preview_frame.supported_actions and legal(preview_frame)==[172,173]
        undone=step(s,preview_frame,173)
        assert undone.state.vector==start.state.vector and legal(undone)==legal(start)
        preview_frame=step(s,undone,110+index)
        end=step(s,preview_frame,172)
        assert end.page=='REMOVE_LEAVE' and legal(end)==[110] and end.policy_mask==end.supported_actions
        map_frame=step(s,end,110)
        assert map_frame.state.vector[6]==5 and map_frame.state.vector[2]==grid['gold']
        actual=[(ids[int(map_frame.state.vector[k])-1],int(map_frame.state.vector[k+1])) for k in range(706,898,2) if map_frame.state.vector[k]]
        deck=[(ids[int(before[k])-1],int(before[k+1])) for k in range(706,898,2) if before[k]]
        assert actual==deck[:location]+deck[location+1:]
        if grid['shown'][index]==real['selected']:
            assert actual==[(c[1],c[2]) for c in final['deck']]
        rows.append(dict(action=110+index,deck_position=location,card=shown[index],remaining=actual))
    survey.campaign.write(survey.HERE/'CLERIC.json',dict(original=survey.campaign.sha(survey.HERE/'CLERIC_ORIGINAL.json'),
                          seed=row['seed'],original_inputs=len(real['commands'])+len(real['grids'])-1,positions=rows))


if __name__=='__main__':
    run()
