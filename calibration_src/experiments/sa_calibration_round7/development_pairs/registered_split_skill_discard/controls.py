from . import source,candidate
from ..registered_retired_turns import cohort
from ..following_combat.capture import replay
from ..registered_death_inventory_a39 import inventory

def run():
    cases=[]
    for i in (1047,1165,5691,6226):
        p,r=cohort.record(i);e,_,f=replay(candidate,r['source_job'],r['inputs'])
        after=r['after'];m=inventory.previous.snapshot(e,f)
        assert f.engine_steps==after['steps'] and list(f.action_gaps)==after['gaps'] and [j for j,on in enumerate(f.supported_actions) if on]==after['full_actions']
        import json
        assert json.loads(json.dumps(m['rows']))==after['rows']
        cases.append(dict(index=i,source=inventory.previous.d.sha(p),task=after['selection']['task_name'],gaps=f.action_gaps,
            new_deaths=r['summary']['new'],order=after['rows']['physical_order']))
    inventory.previous.d.write(source.HERE/'CONTROLS.json',dict(signature=candidate.interface_signature().state_sha256,cases=cases))
if __name__=='__main__':run()
