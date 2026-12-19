"""Compare the independently recorded live states and controls throughout the ordinary start."""
import gzip
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round3.fresh import replay as view
from ..joint_reward_stops import source
from . import original,edition
from ...background_native.adjudicate import bind_native,canonical_power_names
from ...background_native import potion_identity
from ..combined_hand_and_sear import native_compare,campaign as runner

def readlines(path):
    with gzip.open(path,'rt') as stream:return [json.loads(x) for x in stream]

def run(folder,plan_name):
    plan=source.campaign.read(folder/plan_name)
    result=source.campaign.read(folder/'ELITE_NATURAL.json')
    for filename,digest in result['files'].items():assert source.campaign.sha(folder/filename)==digest
    journal=readlines(folder/'ELITE_NATURAL_ACTIONS.jsonl.gz')
    packets={(r['session'],r['sequence']):r for r in readlines(folder/'ELITE_NATURAL_packets.jsonl.gz')}
    assert len(journal)==result['matched_actions']
    with TemporaryDirectory() as directory:
        cap=Path(directory)/'native'
        cap.write_bytes(gzip.decompress((folder/'ELITE_NATURAL_native.jsonl.gz').read_bytes()))
        bind_native(journal,packets,[cap],result['original_launch'])
    seen=Counter();snapshots=[potion_identity.canonical(r['before'],seen) for r in journal]
    snapshots.append(potion_identity.canonical(journal[-1]['after'],seen))
    groups=Counter();differences=[]
    with runner.geometry.for_runtime(edition),runner.geometry.using(edition.interface_signature()):
        e,s,f=source.replay(edition,plan['job'],[])
        compare=native_compare.comparator(edition.interface_signature().metadata())
        for i,snap in enumerate(snapshots):
            current=dict(snap['raw']['game_state']);key=(snap['session'],snap['sequence'])
            current['public_run_keys']=view.NATIVE[key]['public_run_keys']
            checked=set(view.original(snap))|{'terminal','won'}
            diff=compare(e,f,snap)
            if current.get('combat_state') and f.state.vector[7]:
                actual,model=native_compare.decoded(current,f,e);actual=canonical_power_names(current,actual)
                for name in ('draw_multiset','discard_multiset','exhaust_multiset','incoming','all_player_powers','all_living_monster_powers','corpse_powers'):
                    if name not in actual:continue
                    checked.add(name)
                    if actual[name]!=model[name]:diff[name]=dict(original=actual[name],model=model[name])
            groups.update(checked)
            if diff:differences.append(dict(after_actions=i,floor=current['floor'],screen=current['screen_type'],fields=diff))
            if i<len(journal):f=source.step(s,f,plan['rows'][i]['action'])
    out=dict(registered_development_seed=plan['seed'],signature=edition.interface_signature().state_sha256,native=source.campaign.sha(folder/'ELITE_NATURAL.json'),
        decisions=len(journal),states=len(snapshots),measured_fields=dict(groups),group_checks=sum(groups.values()),differences=differences)
    source.campaign.write(folder/'ELITE_FIELDS.json',out)
    print(len(journal),len(snapshots),out['group_checks'],[(d['after_actions'],list(d['fields'])) for d in differences][:10],flush=True)
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['extended']:run(original.HERE,'FULL_PREFIX.json')
    else:run(source.HERE,'ELITE_PREFIX.json')
