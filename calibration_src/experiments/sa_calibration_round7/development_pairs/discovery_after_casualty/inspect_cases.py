"""Revisit the ten archived discovery menus on the registered S3652 environment."""
import json
from pathlib import Path
from ... import campaign
from ...wall.verify import legal
from ..following_combat.capture import replay,step
from ..combined_hand_and_sear import edition
from ..gremlin_thieves.probe import snapshot

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'death_causes'

def run():
    data=campaign.read(OLD/'GROUPS.json')
    cases=[]
    for item in data['groups']['pending_discovery']:
        path=OLD/'cases'/f"{item['index']}.json"
        row=campaign.read(path)
        e,s,f=replay(edition,row['job'],[])
        for j,action in enumerate(row['prefix']):
            if action not in legal(f):break
            before=f
            f=step(s,f,action)
        else:j=len(row['prefix'])
        state=snapshot(e,f);w=state['rows']
        cases.append(dict(index=row['index'],source=campaign.sha(path),job=row['job'],prefix=row['prefix'],
            reached=j,frame_actions=legal(f),page=f.page,gaps=f.action_gaps,selection=e._raw.choice_metadata['selection'],
            raw_choices=e._raw.choice_metadata['choices'],input=w['input'],after=state,
            physical_actions=[(b.policy_id,b.simulator_id,b.operation) for b in e._raw.bindings]))
        print(row['index'],j,len(row['prefix']),f.page,f.action_gaps,e._raw.choice_metadata['selection']['task_name'],
            [(c['kind_name'],c['parameters']) for c in e._raw.choice_metadata['choices']][:4],flush=True)
    records=json.loads(json.dumps(cases,default=dict))
    campaign.write(HERE/'CURRENT.json',dict(signature=edition.interface_signature().state_sha256,cases=records))
if __name__=='__main__':run()
