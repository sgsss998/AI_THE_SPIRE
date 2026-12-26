from collections import Counter
from . import edition,source
from ...background_native.offscreen_probe import RETAIL

def run():
    rows=[source.campaign.read(p) for p in sorted(source.HERE.glob('NATURAL_*.json'))]
    assert len(rows)==34 and all(r['signature']==edition.interface_signature().state_sha256 and r['matching_prefix']==r['old_decisions']==r['decisions'] and r['determinism']['matched'] for r in rows)
    complete=[r for r in rows if not r['first_menu_after']]
    assert len(complete)==5 and all(r['first_partial'] is None and r['first_semantic'] is None and not r['incomplete'] for r in complete)
    paired=sorted(source.HERE.glob('PAIRED_*_*.json'))
    assert len(paired)==6
    source.campaign.write(source.HERE/'SMOKE_RESULT.json',dict(signature=edition.interface_signature().state_sha256,retail_jar=RETAIL,
        complete_seeds=[r['index'] for r in complete],complete_count=len(complete),all_checked=len(rows),
        not_yet_complete=len(rows)-len(complete),all_actions=sum(r['decisions'] for r in rows),
        smoke_actions=sum(r['decisions'] for r in complete),replays={str(r['index']):r['output_route'] for r in rows},
        paired={p.name:source.campaign.sha(p) for p in paired},counts=dict(Counter(r['stop'] for r in rows))))
if __name__=='__main__':run()
