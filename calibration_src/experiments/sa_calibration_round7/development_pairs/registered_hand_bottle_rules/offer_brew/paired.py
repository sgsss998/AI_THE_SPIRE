"""Match all retail input branches, including actual rolls, generated card identity and dead/live targets."""
from . import edition,session
from .. import source
from ..deferred.paired import convert
from ...registered_setup_optional.paired import bind_cards
from ...fixed_hand_bottles.session import reader as fixed
from ...elite_modifiers.paired_orders import POTIONS
from ....ordinary_pairs.horn import cards
from ....background_native.offscreen_probe import RETAIL
from silent_env.observation import schema

def run(path):
    original=source.campaign.read(path);casefile=source.HERE/'LATER_9005.json';case=source.campaign.read(casefile)
    assert original['source']==RETAIL and original['case']==source.campaign.sha(casefile) and original['status']=='settled' and original['errors']==[]
    e,s,f=source.replay(edition,case['job'],case['prefix'][:-1]);names=e._source._backend.CARD_IDS
    seen={};records=[];offered=None;face=None;active=None
    for k,row in enumerate(original['rows']):
        w=row['witness'];cmd=row['command'];menu=row['menu'];v=f.state.vector
        assert not edition.checks.audit_frame(f) and not f.action_gaps and f.policy_mask==f.supported_actions
        assert s.real_action_mask(frame_id=f.frame_id)==f.policy_mask
        assert (w['hp'],w['max_hp'],w['block'],w['energy'])==(v[0],v[1],v[900],v[901])
        assert [POTIONS.get(t,'Potion Slot') for t in v[17:19]]==w['belt']
        assert list(map(int,w['potion_rng']))==list(session.brew.reader().stream(e._source._env))
        for j,enemy in enumerate(w['enemies']):
            i=993+52*j
            internal={'SpikeSlime_S':'SPIKE_SLIME_S','AcidSlime_M':'ACID_SLIME_M'}[enemy['id']]
            assert v[i]==schema()['enums']['MonsterId'][internal]+1
            assert (v[i+1],v[i+3],bool(v[i+6]))==(enemy['hp'],enemy['block'],not enemy['gone'])
            assert not enemy['powers'] and not any(v[i+10:i+52])
        h,d,draw=cards(e)[:3]
        if face is not None and cmd=='stop':
            new=w['hand'][-1];actual=h[-1]
            assert new[1]==face==names[actual[0]-1] and new[0] not in seen and actual[1] not in seen.values()
            assert new[0] not in {card[1] for card in offered}
            seen[new[0]]=actual[1]
        for which,pile in [('hand',h),('discard',d),('draw',draw),('exhaust',fixed().exhaust(e._source._env))]:
            bind_cards(seen,pile,w[which],names,k==0)
        if row['screen']=='CARD_REWARD':
            faces=[r['id'] for r in menu['cards']]
            assert [names[int(r['parameters'][0])-1] for r in e._raw.choice_metadata['choices']]==faces
            identity=tuple((r['id'],r['uuid'],r['cost']) for r in menu['cards'])
            if offered:assert offered==identity
            offered=identity
            legal={110,111,112}
            for j,(_,use,drop,target) in enumerate(row['inventory']):
                assert not target
                if use:legal.add(70+j)
                if drop:legal.add(105+j)
            assert set(source.legal(f))==legal and not menu['skip_available'] and 'skip' not in row['rights']
            queued=[int(x-session.brew.GRANT) for x in v[session.brew.START:session.brew.START+50] if x]
            assert len(queued)==len(w['queue']) and all(z[0]=='ObtainPotionAction' for z in w['queue'])
            if queued:active=[POTIONS[x] for x in queued]
        if cmd=='stop' and active:assert active==w['belt']
        if cmd.startswith('pick '):idx=int(cmd.split()[1]);aid=110+idx;face=offered[idx][0]
        else:aid=convert(cmd)
        records.append(dict(command=cmd,menu=source.legal(f),offers=offered,belt=w['belt'],potion_rng=w['potion_rng'],queue=w['queue']))
        if aid is not None:
            before=f;f=source.step(s,f,aid);issues=edition.checks.audit_transition(before,aid,f)
            assert not issues,(cmd,issues)
    return dict(signature=edition.interface_signature().state_sha256,retail=source.campaign.sha(path),jar=RETAIL,
                source=source.campaign.sha(casefile),branches=records,instances=seen)

if __name__=='__main__':
    for p in sorted(edition.HERE.glob('RETAIL_*.json')):
        r=run(p);source.campaign.write(edition.HERE/p.name.replace('RETAIL','PAIR'),r);print(p.name,len(r['branches']),flush=True)
