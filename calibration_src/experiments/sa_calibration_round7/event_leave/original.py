"""Read actual result buttons and the player's held-potion permissions in the same frames."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from experiments.policy_composed import result_evidence as original
from experiments.sa_calibration_round6.reference import write
from experiments.reward_mask_parity193.verify import retail
from experiments.sa_calibration_round7.event_results import retail as later

HERE=Path(__file__).resolve().parent
def run():
    validated=original.inspect()
    index=json.loads(original.INDEX.read_bytes())
    real=[]
    for f in index['frames']:
        if f['phase']!=1:continue
        archive=original.ARCHIVE/f['source']
        row=json.loads(archive.read_bytes().splitlines()[f['line']-1]);raw=row['raw'];g=raw['game_state']
        assert g['screen_type']=='EVENT' and len(g['choice_list'])==1 and 'choose' in raw['available_commands']
        assert not set(raw['available_commands'])-{'choose','potion','key','click','wait','state'}
        belts=[{k:p[k] for k in ('id','can_use','can_discard')} for p in g['potions']]
        real.append(dict(event=f['event'],raw=row['raw_hash'],original_choice=g['choice_list'],commands=raw['available_commands'],belts=belts))
    assert len(real)==len(validated)==15
    result=json.loads((later.HERE/'RETAIL.json').read_text())
    assert set(original.OBSERVED_LEAVES)==set(r['event'] for r in real)
    return dict(actual_pages=real,historical_leave_receipts=validated,additional_branch_receipts=result,original_potion_rules=retail())
if __name__=='__main__':write(HERE/'ORIGINAL.json',run())
