"""Capture the actual model observation on each retail end-turn containing Burn."""
from pathlib import Path
from unittest.mock import patch
from ... import campaign
from ...background_native.development_start import HERE as NATIVE
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import native_compare
from ..card_instances_fresh.prefix import journal
HERE=Path(__file__).resolve().parent
SOURCE=NATIVE/'development/random08/charm01'

def run():
    actions=journal(SOURCE/'ACTIONS.jsonl')
    interesting={}
    for row in actions:
        g=row['before']['raw']['game_state'];combat=g.get('combat_state') or {}
        if row['command']=='end' and any(c['id']=='Burn' for c in combat.get('hand',[])):
            for phase in ('before','after'):
                snap=row[phase]
                interesting.setdefault((snap['session'],snap['sequence']),[]).append((row['index'],phase))
    data={}
    base=native_compare.methods.make_comparator
    def make(signature):
        compare=base(signature)
        def wrapped(engine,frame,snap):
            issues=compare(engine,frame,snap)
            key=(snap['session'],snap['sequence'])
            if key in interesting:
                v=frame.state.vector
                for index,phase in interesting[key]:
                    entry=data.setdefault(index,{})
                    ids=engine._source._backend.CARD_IDS
                    entry[phase]=dict(hp=v[0],block=v[900],turn=int(v[902])+1,monster=list(v[993:1045]),
                        model_hand=[[ids[int(v[i])-1],int(v[i+1])] for i in range(1253,1313,6) if v[i]],
                        ending=frame.done,issues=issues)
            return issues
        return wrapped
    with patch.object(native_compare.methods,'make_comparator',make):
        result=native_compare.adjudicate(SOURCE,full.__name__,True)
    assert result['journal_sha256']==campaign.sha(SOURCE/'ACTIONS.jsonl') and len(data)==len(interesting)//2
    campaign.write(HERE/'PHYSICAL.json',dict(journal=result['journal_sha256'],edition=full.__name__,by_action=data))
    print([(i,x['before']['hp'],x['after']['hp'],x['before']['monster'][:12],x['after']['monster'][:12]) for i,x in data.items()],flush=True)
if __name__=='__main__':run()
