"""Feed the untouched original R6 states to the future collector. No native process is started."""
from pathlib import Path
import importlib,json,sys
from .offscreen_probe import ROOT,R6,HERE,digest

def config():
    policy=ROOT/'experiments/sa_calibration_round3/fresh/policy.py'
    return dict(snapshot=str(R6/'transport_snapshot'),original_policy=str(policy),policy_sha256=digest(policy))

def verify():
    sys.path.insert(0,str(HERE))
    try:peer=importlib.import_module('fresh_peer')
    finally:sys.path.pop(0)
    tools=peer.native_tools(config())
    src=ROOT/'experiments/sa_calibration_round6/fresh/ACTIONS.jsonl'
    journal=[json.loads(s) for s in src.read_text().splitlines()];rows=[];prior=None
    for r in journal:
        f=r['before'];aid,cmd,key,act,leg,why=peer.select_action(f,prior,tools)
        witnesses=tools[3](act,f['raw'],r['after']['raw'])
        checked=peer.verified(f,key,r['after']) if key else bool(witnesses)
        rows.append(dict(index=r['index'],aid=aid,original_aid=r['aid'],transport=cmd,witness=bool(checked)))
        prior=r
    return dict(archive=digest(src),total=len(rows),agreement=sum(x['aid']==x['original_aid'] for x in rows),witnessed=sum(x['witness'] for x in rows),rows=rows)

if __name__=='__main__':
    obj=verify();(HERE/'FRESH_OFFLINE.json').write_text(json.dumps(obj,indent=2)+'\n');print(obj['total'],obj['agreement'],obj['witnessed'],[r for r in obj['rows'] if not r['witness']][:4])
