"""Retry the blank-seed original in a separate profile, preserve the recorded actions, then finish."""
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
from uuid import uuid4
from ..registered_match_recording import run as old
from . import policy

HERE = Path(__file__).resolve().parent
NAME = 'random31'
SOURCE = old.fresh.HERE/'development'/NAME/'recording'

def with_prefix(peer,actions):
    anchor="                ident=(snapshot['decision_hash'],aid)"
    assert peer.count(anchor)>=1
    code = """
                if index < len(PREFIX_ACTIONS):
                    expected_id,expected_command=PREFIX_ACTIONS[index]
                    if (expected_id,expected_command)!=(aid,cmd):
                        finish('different_recorded_command',step=index+1,expected=expected_command,observed=cmd)
                        return
                else:
                    alternative=next_card(g,legal,aid,(snapshot['decision_hash'],aid) in recent)
                    if alternative is not None:
                        aid=alternative;act=tools[0].from_id(aid);cmd=act.to_command();key=None
                        reason='choose a distinct physical Astrolabe card or confirm'
"""
    peer=peer.replace('def main(root):',Path(policy.__file__).read_text()+'\nPREFIX_ACTIONS='+repr(actions)+'\n\ndef main(root):')
    return peer.replace(anchor,code+anchor,1)

def transform(peer):
    original = [json.loads(r) for r in (SOURCE/'ACTIONS.jsonl').read_text().splitlines()]
    actions = [(r['aid'],r['command']) for r in original]
    assert len(actions)==330 and actions[-2:]==[(120,'choose 10')]*2
    return with_prefix(peer,actions)

def record_blank(number):
    from ..registered_wing_and_split import edition
    old.fresh_game(number,edition,lambda peer:with_prefix(peer,[]))

def run(attempt):
    dest = HERE/'runs'/attempt
    dest.mkdir(parents=True,exist_ok=False)
    stop=json.loads((SOURCE/'RESULT.json').read_bytes())
    saved=json.loads((SOURCE/'AUTOSAVE_SEED.json').read_bytes())
    assert stop['actions']==330 and not saved['seed_set'] and 'Repeated native decision' in stop['cause']
    seed=saved['seed']
    def display(root,key):
        assert key==NAME
        java,props,cp=old.compile_sources(root,old.ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        result=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],text=True)
        first,visible,last=result.strip().split('=');assert first==last==str(seed)
        return visible
    reserve=json.loads((SOURCE/'START_INPUT.json').read_bytes())
    receipt={k:reserve[k] for k in ('freeze','freeze_sha256','seed_inventory','seed_inventory_sha256')}
    receipt.update(seed_argument='previous blank-seed original',development_archive=NAME,launch_id=str(uuid4()),
                   begun=time.time(),initial_trace=old.digest(SOURCE/'ACTIONS.jsonl'),first_stop=stop['cause'])
    old.collect.write_json(dest/'START_INPUT.json',receipt)
    with patch.dict(old.known_probe.ARCHIVES,{NAME:(0,seed,receipt['initial_trace'])}),patch.object(old.known_probe,'instructions',display):
        status=old.owned(dest,receipt,transform)
    print(NAME,attempt,status,flush=True)

if __name__=='__main__':
    import sys
    if sys.argv[1]=='blank':
        record_blank(int(sys.argv[2]))
    else:
        run(sys.argv[1])
