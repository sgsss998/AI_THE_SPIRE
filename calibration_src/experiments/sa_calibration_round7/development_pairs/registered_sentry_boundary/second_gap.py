"""Locate the first difference across all five original choices, including the second casualty."""
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ..following_combat.capture import replay,step
from . import source, edition

def compare(engine, frame, original):
    snap=source.snapshot(engine,frame)
    candidates=[170]
    targets=[i for i,m in enumerate(original['actors']) if not m['gone']]
    for i,(name,rank,uid,playable) in enumerate(original['hand']):
        if not playable: continue
        if name in ('Dash','Strike_G','Predator'):
            candidates.extend((j+1)*10+i for j in targets)
        elif name in ('Survivor','Defend_G'): candidates.append(i)
        else: raise ValueError(name)
    sim=dict(menu=snap['public'],hp=int(frame.state.vector[0]),block=int(frame.state.vector[900]),
             energy=int(frame.state.vector[901]),turn=int(frame.state.vector[902])+1)
    game=dict(menu=sorted(candidates), **{k:original[k] for k in ('hp','block','energy','turn')})
    for k,group in zip(('hand','discard','draw','exhaust'),[*snap['piles'][:3],snap['exhaust']],strict=True):
        sim[k]=[(snap['names'][c[0]-1],c[2]) for c in group]
        game[k]=[(c[0],c[1]) for c in original[k]]
    sim['actors']=[(m['hp'],m['block'],m['targetable'],m['powers']) for m in snap['rows']['rows']]
    game['actors']=[(m['hp'],m['block'],not m['gone'],{k.upper():v for k,v in m['powers'].items()}) for m in original['actors']]
    for k in ('ai','card','shuffle'):
        sim[k]=snap['hidden'][k];game[k]=list(map(int,original['hidden'][k]))
    return {k:dict(sim=sim[k],retail=game[k]) for k in sim if sim[k]!=game[k]}

def run():
    job, actions=source.inputs()
    doc=source.campaign.read(source.HERE/'RETAIL_SECOND.json')
    assert doc['source']==RETAIL and doc['case']==source.campaign.sha(source.HERE/'CASE.json')
    engine,session,frame=replay(edition,job,actions[:-1])
    notes=[]
    for j,r in enumerate(doc['rows']):
        before=None if not j else doc['actions'][j-1]
        if j: frame=step(session,frame,before)
        notes.append(dict(step=196+j,action=before,differences=compare(engine,frame,r)))
    first=next((n['step'] for n in notes if n['differences']),None)
    source.campaign.write(source.HERE/'SECOND_GAP.json',dict(signature=edition.interface_signature().state_sha256,
                          source=source.campaign.sha(source.HERE/'RETAIL_SECOND.json'),first_difference=first,rows=notes))
    print([(x['step'],list(x['differences'])) for x in notes],flush=True)

if __name__=='__main__':
    run()
