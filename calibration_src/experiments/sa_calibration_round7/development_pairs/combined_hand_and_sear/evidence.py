"""Replay eleven original policy prefixes and the complete older physical control suites at this signature."""
import gzip,json
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat_belts import evidence as old
from ..combined_combat import evidence as base
from ..escape_serpent_fruit.sample import SIGNED
from ..following_combat.capture import replay,step,legal
from ..fixed_hand_bottles import verify as mixed
from ..single_hand_belt import verify as singles
from . import campaign,edition,native_compare
roster=bind(base.roster,edition=edition,native_compare=native_compare,campaign=campaign)
bottles=bind(base.bottles,edition=edition,campaign=campaign)
bowl=bind(old.reward_bowls,edition=edition,campaign=campaign)
reward_bowls=bowl
belt=bind(old.belt,edition=edition,campaign=campaign)

def fixed_eleven(folder):
    files=campaign.files;archive=files.HERE/'regression'/SIGNED
    source=archive/'PHYSICAL_PARTIAL_MENUS.json';listed={r['seed']:r for r in files.read(source)['cases']}
    games=archive/'games.jsonl.gz';results=[]
    with gzip.open(games,'rt') as stream:
        for text in stream:
            row=json.loads(text);case=listed.get(row['seed'])
            if case is None:continue
            assert row['trace_sha256']==case['trace']
            job=dict(seed=row['seed'],process_rng={k:case['job'][k] for k in ('initial_words','shop_pitch')})
            e,s,f=replay(edition,job,[]);wanted={z['index']:z for z in case['partial_menus']};seen=[];other=[]
            for i,a in enumerate(row['actions']+[None]):
                if i in wanted:
                    old=wanted[i];assert f.page==old['screen'] and f.state.vector[3]==old['floor']
                    assert e._raw.packet_sha256==old['physical']['packet'] and not f.action_gaps and f.policy_mask==f.supported_actions
                    seen.append(dict(index=i,floor=int(f.state.vector[3]),page=f.page,old=old['reasons'],previous_actions=old['legal'],
                                     actions=legal(f),actual_input=a,raw_packet=e._raw.packet_sha256))
                elif f.action_gaps:other.append(dict(index=i,gaps=f.action_gaps))
                if a is not None:f=step(s,f,a)
            assert len(seen)==len(wanted) and not other and f.done and f.state.vector[0]==0
            results.append(dict(seed=job['seed'],actions=len(row['actions']),floor=int(f.state.vector[3]),hp=int(f.state.vector[0]),
                                previous_trace=row['trace_sha256'],resolved=seen,new_gaps=other))
    assert len(results)==11 and sum(len(x['resolved']) for x in results)==22
    files.write(folder/'ELEVEN_FIXED.json',dict(edition=edition.__name__,signature=edition.interface_signature().metadata(),
             source=files.sha(source),archive=files.sha(games),input_count=sum(x['actions'] for x in results),cases=results))
    return results

def new_branches(folder):
    data={}
    for label in mixed.TRIALS:data[label]=bind(mixed.pair,edition=edition)(label)
    hand=[singles.review(p,edition) for p in sorted(singles.HERE.glob('single-hand-*.json'))]
    assert len(data)==11 and len(hand)==10
    campaign.files.write(folder/'NEW_HAND_BRANCHES.json',dict(signature=edition.interface_signature().metadata(),mixed=data,single=hand))

def all_cases(folder):
    roster(folder);bottles(folder);base.pair.compare(edition,folder/'CARD_PAIR.json');bowl(folder);belt(folder);new_branches(folder);fixed_eleven(folder)
if __name__=='__main__':
    import sys
    tests={'11':fixed_eleven,'new':new_branches,'roster':roster,'fruit':bottles,'growth':lambda p:base.pair.compare(edition,p/'CARD_PAIR.json'),'bowl':bowl,'belt':belt}
    for n in sys.argv[1:]:
        tests[n](campaign.HERE);print(n,'passed',flush=True)
