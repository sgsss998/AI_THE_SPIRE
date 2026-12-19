"""Bind the controlled final decision to the independent 59-command path from a real Neow start."""
import gzip,json
from . import original,edition
from ...background_native.offscreen_probe import RETAIL
from ..incense_elite_reward import original as parent
def run():
    root=parent.HERE
    nat=original.campaign.read(root/'ELITE_NATURAL.json')
    assert nat['seed']==4216759971218490079 and nat['matched_actions']==59 and nat['screen']=='GRID'
    for name,h in nat['files'].items():assert original.campaign.sha(root/name)==h
    packets=[json.loads(l) for l in gzip.open(root/'ELITE_NATURAL_packets.jsonl.gz','rt')]
    sample=packets[-1]['raw']['game_state'];actors=sample['combat_state']['monsters']
    assert [m['current_hp'] for m in actors]==[25,24,0] and [m['is_gone'] for m in actors]==[False,False,True]
    assert sample['current_hp']==48 and sample['gold']==197 and sample['floor']==7 and nat['source']==RETAIL
    grid=sample['screen_state']['cards'];bind=original.campaign.read(original.HERE/'PAIRED.json')
    assert len({c['uuid'] for c in grid})==6
    for row in bind['choices']:
        actual=original.campaign.read(original.HERE/f"RETAIL_{row['position']}.json")['rows'][3]
        assert (actual['hp'],actual['gold'])==(sample['current_hp'],sample['gold'])
        assert actual['relics']==[[r['id'],r['counter']] for r in sample['relics']]
        for k in ('hand','discard','draw'):
            archive=sample['combat_state'][{'hand':'hand','discard':'discard_pile','draw':'draw_pile'}[k]]
            assert [(c['id'],c['cost'],c['upgrades']) for c in archive]==[(c[0],c[2],c[3]) for c in actual[k]]
        assert [c['id'] for c in grid]==[c[0] for c in actual['grid']]
        assert all(z['current_hp']==r['current_hp'] and z['max_hp']==r['max_hp'] and z['is_gone']==r['is_gone'] and z['powers']==r['powers'] for z,r in zip(actors,actual['enemies'],strict=True))
    original.campaign.write(original.HERE/'NATURAL_ORIGINAL_59.json',dict(signature=edition.interface_signature().state_sha256,
        full_original=original.campaign.sha(root/'ELITE_NATURAL.json'),packets=nat['files'],reached=59,seed=nat['seed'],
        real_grid=[(i,c['id'],c['uuid'],c['cost'],bind['choices'][i]['sim_entity']) for i,c in enumerate(grid)]))
if __name__=='__main__':run()
