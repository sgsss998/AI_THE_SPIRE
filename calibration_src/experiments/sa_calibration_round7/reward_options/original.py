import json
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,read,write
from experiments.reward_frontier193 import verify as prior
from experiments.reward_mask_parity193.verify import retail
from . import open_candidate,survey
from ..death_family.verify import step
from ..wall.verify import legal

def run():
    assert sha(JAR)==RETAIL
    accepted=prior.full_capture(prior.CompactPolicySession())
    ss=sorted((prior.FIX/'fixture_control/observations').iterdir())
    acts=[json.loads(line)['action_id'] for line in (prior.FIX/'fixture_control/actions.jsonl').read_text().splitlines()]
    e=open_candidate.make_engine();s=open_candidate.make_session(e);f=s.reset(1);frames=[]
    for i,folder in enumerate(ss):
        if i in (2,3,4):
            raw=json.loads((folder/'bridge_snapshot.json').read_text());g=raw['raw']['game_state'];p=g['potions']
            choices={171}|{110+j for j,choice in enumerate(g['choice_list'])}
            for j,pot in enumerate(p):
                if pot['can_discard']:choices.add(105+j)
                if pot['can_use']:choices.add(70+j)
            assert f.policy_mask==f.supported_actions and not f.action_gaps and set(legal(f))==choices
            frames.append(dict(index=i,original_hash=raw['raw_hash'],original_choices=g['choice_list'],original_belt=p,checked=sorted(choices)))
        if i<len(acts):f=step(s,f,acts[i])
    ids=('Whetstone','Vajra','InkBottle','PotionBelt','Matryoshka','Pear','CentennialPuzzle','GremlinHorn','OrnamentalFan','HappyFlower','OddlySmoothStone','PenNib','BagOfMarbles','WhiteBeast')
    defs=dump(tuple('relics.'+n for n in ids))
    rules={n:dict(equip=b.get('onEquip()V'),counter=[l for l in b.get('<init>()V',[]) if 'counter:I' in l]) for n,b in defs.items()}
    return dict(game=RETAIL,opening=accepted,exact_menu=frames,original_potion_permissions=retail(),
                original_elite_receipts=sha(survey.HERE.parent/'elite_claims/ORIGINAL.json'),
                linked_blue_key=sha(survey.HERE.parent/'treasure_claims/ORIGINAL.json'),
                physical_full_belt=sha(survey.HERE.parent/'combat_rewards/POTION_CONTROLS.json'),relic_rules=rules)
if __name__=='__main__':write(survey.HERE/'ORIGINAL.json',run())
