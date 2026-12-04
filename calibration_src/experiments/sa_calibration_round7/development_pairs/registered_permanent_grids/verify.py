"""Exercise original UI branches through the public 3652/224 interface and rerun the same development seed."""
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native.offscreen_probe import RETAIL
from ...death_family.thief_rewards.observation.build import build
from ...deep_events.wheel_relics.session import words
from ...opening_edges.shrine.session import observer
from ..discovery_after_casualty import natural
from . import capture,edition,astro_session as rules
from .astrolabe_original import PLANS,ADVANCE

def run(only=None):
    directory=capture.HERE;jobcase=capture.campaign.read(directory/'CASE_1178.json')
    job=jobcase['job'];actions=jobcase['actions'];results=[]
    with TemporaryDirectory() as t:control=build(t,directory/'controlled_rng.cpp','_r7_astro_counterfactual')
    for label,inputs in PLANS.items():
        if only and label!=only:continue
        native=directory/f'ASTRO_{label}.json';evidence=capture.campaign.read(native);rows=evidence['rows']
        assert evidence['peer_sha256']==capture.campaign.sha(directory/'astrolabe_peer.py')
        assert evidence['status']=='settled' and evidence['source']==RETAIL and evidence['physical_positions']==inputs
        e,s,f=capture.replay(edition,job,actions[:-1])
        env=e._source._env
        control.advance(env,ADVANCE.get(label,0));initial=rows[0]['deck'];transcript=[]
        for j,original in enumerate(rows):
            v=f.state.vector;actual=words(observer().audit(env)['all_rng'][6])
            assert actual==tuple(original['rng'])
            assert [int(v[k]) for k in (0,1,2,3)]==[original[k] for k in ('hp','max_hp','gold','floor')],(label,j,f.page,v[:6],original['hp'],original['max_hp'])
            assert [[e._source._backend.CARD_IDS[k-1],up] for k,up in capture.items.deck(v)]==[c[:2] for c in original['deck']]
            buttons=capture.legal(f);selected=[];where=None
            if j==0:
                assert f.page==rules.old.PICKER and original['screen']=='BOSS_REWARD'
                a=actions[-1]
            elif j==len(rows)-1:
                assert original['screen']=='CHEST' and f.supported_actions[171]
                chosen=set(rows[-2]['selected']+[rows[-2]['chose']])
                assert original['deck'][:-3]==[c for i,c in enumerate(initial) if i not in chosen]
                assert all(c[2] not in {x[2] for x in initial} for c in original['deck'][-3:])
                a=None
            else:
                where=original['shown'];n=len(where)
                selected=list(e._boss_cards.selected)
                assert selected==original['selected'] and f.page==rules.old.PAGE
                assert not f.action_gaps and f.policy_mask==f.supported_actions and buttons==list(range(110,110+n))
                assert tuple(v[2684:2684+n])==tuple(203+x for x in where)
                assert [bool(v[325+i*6]) for i in range(n)]==[x in selected for x in where]
                a=110+where.index(original['chose'])
            transcript.append(dict(original=original['screen'],command=original.get('command'),action=a,legal=buttons,
                                   selected=selected,physical=where,rng=list(actual)))
            if a is not None:
                prior=f;f=capture.step(s,prior,a)
                assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(prior,a,f)
        results.append(dict(branch=label,original=capture.campaign.sha(native),rows=transcript))
        print(label,len(transcript),flush=True)
    if only:return results
    result=bind(natural.one,edition=edition)(dict(job=job,prefix=actions))
    assert result['unchanged_prefix'] and result['decisions']>len(actions)
    capture.campaign.write(directory/'CHECK.json',dict(signature=edition.interface_signature().state_sha256,branches=results,
        frames=sum(len(b['rows']) for b in results),natural=result))
    print(result,flush=True)
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
