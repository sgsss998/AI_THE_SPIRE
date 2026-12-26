"""Compare all command candidates exposed by the original bridge, independently of the action the policy took."""
import gzip,json,sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round3.fresh import replay as view
from ....background_native.adjudicate import bind_native
from ..reward import source,edition
from ...combined_hand_and_sear import native_compare,campaign
from ...following_combat.capture import replay,step,legal
from . import grid
from .plan import HERE
def run(name):
    folder=HERE/name;p=folder/'CONTROL_CANDIDATES.json.gz';observed=json.load(gzip.open(p))
    journal=[json.loads(x) for x in gzip.open(folder/'ELITE_NATURAL_ACTIONS.jsonl.gz','rt')]
    plan=source.campaign.read(folder/'PLAN.json');output=[]; counts=Counter();details=Counter()
    assert len(observed)>=len(journal)
    result=source.campaign.read(folder/'ELITE_NATURAL.json')
    packets={(r['session'],r['sequence']):r for r in map(json.loads,gzip.open(folder/'ELITE_NATURAL_packets.jsonl.gz','rt'))}
    with TemporaryDirectory() as tmp:
        native=Path(tmp)/'native';native.write_bytes(gzip.decompress((folder/'ELITE_NATURAL_native.jsonl.gz').read_bytes()))
        bind_native(journal,packets,[native],result['original_launch'])
    hand_details=[]
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        e,s,f=replay(edition,plan['job'],[])
        for idx,r in enumerate(journal):
            snap=r['before'];g=snap['raw']['game_state'];ui=g['screen_type'];o=observed[idx]
            assert (snap['raw_hash'],snap['session'],snap['sequence'])==(o['packet'],o['session'],o['sequence']) and o['index']==idx
            if ui=='SHOP_SCREEN' and 'choice_list' not in g and 'choose' not in snap['raw']['available_commands']:
                snap=dict(snap,raw=dict(snap['raw'],game_state=dict(g,choice_list=[])))
            copied=dict(r,before=snap)
            matches={};unknown=[]
            for aid,cmd in o['commands']:
                try:mapped,_=grid.original_action(dict(copied,aid=aid,command=cmd),f,e,native_compare.original_action)
                except (AssertionError,KeyError,ValueError,IndexError) as err:
                    unknown.append([aid,cmd,type(err).__name__,str(err)[:160]])
                    continue
                matches.setdefault(mapped,[]).append([aid,cmd])
            if ui=='HAND_SELECT':
                native=view.NATIVE[(snap['session'],snap['sequence'])];rule=native['independent_legal_actions']
                ss=g['screen_state'];added=[]
                for item in rule['semantic_actions']:
                    kind=item['type']
                    if kind in ('choose','unchoose'):
                        group,sub,offset=('hand','choice_index',110) if kind=='choose' else ('selected','selected_index',179)
                        slot=item[sub];card=ss[group][slot]
                        assert (item['object_id'],item['object_uuid'])==(card['id'],card['uuid'])
                        aid=offset+slot
                    elif kind=='confirm':aid=172
                    elif kind=='potion_discard':
                        slot=item['potion_index'];assert g['potions'][slot]['id']==item['object_id'];aid=105+slot
                    else:continue
                    if aid not in matches:added.append((aid,kind));matches[aid]=[[aid,'native '+kind]]
                if 'potion' in snap['raw']['available_commands']:
                    for slot,pot in enumerate(g['potions']):
                        if pot['id']=='LiquidMemories' and pot['can_use'] and not pot['requires_target'] and 70+slot not in matches:
                            matches[70+slot]=[[70+slot,'native potion use']];added.append((70+slot,'bottle.can_use'))
                if added:hand_details.append(dict(index=idx,added=added))
            public=set(legal(f));actual=set(matches)
            missing=sorted(actual-public);extra=sorted(public-actual)
            counts['decisions']+=1;counts['native_candidates']+=len(o['commands']);counts['mapped_candidates']+=len(o['commands'])-len(unknown)
            equal=not unknown and not missing and not extra
            counts['menus_equal']+=equal
            if not equal:
                details[(ui,tuple(f.action_gaps),len(unknown)>0,bool(missing),bool(extra))]+=1
                output.append(dict(index=idx,floor=g['floor'],screen=ui,missing=missing,additional=extra,unmapped=unknown,public=sorted(public),bound=matches))
            if f.page=='LIQUID_MEMORIES_DISCARD':
                assert equal and public==set(range(110,116))
            f=step(s,f,plan['rows'][idx]['action'])
    source.campaign.write(folder/'MENU_CHECKED.json',dict(signature=edition.interface_signature().state_sha256,source=source.campaign.sha(p),counts=dict(counts),supplementary_hand_receipts=hand_details,
        differing_scenes=[dict(scene=k,count=v) for k,v in details.items()],open=output,
        scope='Available commands emitted by the original bridge and their model bindings. Native hand action witnesses and explicit bottle capabilities supplement the command list. Other unexposed game UI is outside this audit.'))
    print(counts,details,flush=True)
if __name__=='__main__':run(sys.argv[1])
