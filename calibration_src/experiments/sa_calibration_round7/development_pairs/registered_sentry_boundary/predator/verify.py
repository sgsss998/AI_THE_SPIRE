"""Check every original decision since Dash, including Predator's poison removal and target menu."""
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL
from .... import campaign as files
from ...following_combat.capture import replay,step
from .. import source
from ..second_gap import compare
from . import edition

HERE=Path(__file__).resolve().parent
def run():
    job,actions=source.inputs()
    path=source.HERE/'RETAIL_SECOND.json'
    doc=files.read(path)
    assert doc['source']==RETAIL and doc['case']==files.sha(source.HERE/'CASE.json')
    e,s,f=replay(edition,job,actions[:-1])
    rows=[]
    for j,r in enumerate(doc['rows']):
        action=None if not j else doc['actions'][j-1]
        if j:
            after=step(s,f,action)
            assert not edition.checks.audit_transition(f,action,after)
            f=after
        assert not edition.checks.audit_frame(f)
        rows.append(dict(step=196+j,action=action,differences=compare(e,f,r)))
    result=dict(signature=edition.interface_signature().state_sha256, source=files.sha(path),rows=rows)
    files.write(HERE/'PAIRED.json',result)
    assert not any(row['differences'] for row in rows),[(row['step'],list(row['differences'])) for row in rows]
    print(result['signature'],rows[-1]['step'],flush=True)

if __name__=='__main__':
    run()
