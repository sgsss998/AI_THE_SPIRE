"""Read the completed development shards and reproduce every first unavailable action on the new release."""
import gzip,json,sys
from pathlib import Path
from ... import campaign
from ..casualty_and_endgame import edition as parent
from ..following_combat.capture import replay,step,legal
from ..gremlin_thieves.probe import snapshot
HERE=Path(__file__).resolve().parent
OLD=campaign.RUNS/'development-joint-rewards-10000'
IDS=(566,759,939,1034,1047,1054)
def old(i):
    job=campaign.read(OLD/'manifest.json')['jobs'][i]
    shard=OLD/f'shard-{i//100:04d}.jsonl.gz'
    with gzip.open(shard,'rt') as z:row=next(v for v in map(json.loads,z) if v['seed']==job['seed'])
    assert job['index']==i
    return row,job,shard
def snap(e,f):
    state=snapshot(e,f);w=state['rows']
    return dict(**state,public_page=f.page,gaps=f.action_gaps,steps=f.engine_steps,packet=e._raw.packet_sha256,
        physical_actions=[(b.policy_id,b.simulator_id,b.operation) for b in e._raw.bindings],choices=e._raw.choice_metadata['choices'],
        selection=e._raw.choice_metadata['selection'],cards=e._source._backend.CARD_IDS)
def run(i):
    original,job,shard=old(i);e,s,f=replay(parent,job,[]);actions=original['actions'];before=None;crossed=0
    for j,a in enumerate(actions):
        if a not in legal(f):break
        if j+5>=len(actions):
            if before is None:before=[]
            before.append(dict(action=a,frame=snap(e,f)))
        f=step(s,f,a);crossed=j+1
    final=snap(e,f);w=final['rows'];names=e._source._backend.CARD_IDS
    data=dict(index=i,job=job,signature=parent.interface_signature().state_sha256,source=campaign.sha(shard),old_reason=original['cause'],
        old_floor=original['engine_floor'],old_end=original['reason'],prefix=actions,crossed=crossed,before=before,final=final,all_start_actions=original['stop'].get('action'))
    campaign.write(HERE/f'CASE_{i}.json',json.loads(json.dumps(data,default=dict)))
    print(i,job['seed'],len(actions),crossed,f.page,f.action_gaps,legal(f),int(f.state.vector[3]),'last=',actions[-5:],'order',w['physical_order'],'queue',w['queue'],'input',w['input'],
        'monsters',[(m['id'],m['hp'],m['max'],m['block'],m['powers']) for m in w['rows']], 'items',final['relics'], 'held',final['belt'],
        'hand',[(names[c[0]-1],*c[1:5]) for c in final['piles'][0]], 'abilities',final['physical_actions'],'picked',final['selection'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else IDS:run(i)
