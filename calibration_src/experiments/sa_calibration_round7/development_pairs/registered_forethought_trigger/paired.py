"""Compare cards by original UUID and simulator instance, including changes of mind and the bottom card."""
from hashlib import sha256
from . import capture, edition, original
from ..following_combat.capture import replay, step, legal
from ..mushroom_discard_picker.paired import retail_cost
from ...background_native.offscreen_probe import RETAIL

def run(branch):
    p=capture.HERE
    data=capture.campaign.read(p/'INPUT.json')
    source=p/f'ORIGINAL_{branch}.json'
    real=capture.campaign.read(source)
    digest=lambda text:sha256(text.encode()).hexdigest()
    assert real['source']==RETAIL and real['status']=='settled' and real['input']==capture.campaign.sha(p/'INPUT.json')
    assert real['peer']==digest(original.control(branch)) and real['fixture_sources']['FixtureHand.java']==digest(original.java())
    e,s,f=replay(edition,data['job'],data['prefix'][:-1])
    faces=e._source._backend.CARD_IDS
    uuid={}
    proof=[]
    for j,row in enumerate(real['rows']):
        view=row['object_state'];v=f.state.vector
        piles=capture.choices.cards(e)
        hand,discard,draw=piles[:3]
        assert view['hp']==v[0]==1 and view['energy']==v[901]==0
        assert v[993+1]==view['enemies'][0]['hp']==67 and not any(v[17:22])
        selected=()
        if row['screen']=='HAND_SELECT':
            layout=e._remaining_menu.layout
            selected=tuple(hand[k] for k in layout.selected)
            hand=tuple(hand[k] for k in layout.remaining)
            assert f.page==capture.choices.HAND_PAGE
            assert row['limits']=={'max_cards':1,'can_pick_zero':False}
            expected=set(range(110,110+len(hand)))|({179,172} if selected else set())
            assert set(legal(f))==expected and ('confirm' in row['commands'])==bool(selected)
        for kind,stack in [('hand',hand),('discard',discard),('draw',draw),('selected',selected)]:
            actual=view[kind]
            if kind=='selected' and row['screen']!='HAND_SELECT':
                if actual:
                    assert j==len(real['rows'])-1 and actual==view['draw'][:1]
                continue
            assert len(actual)==len(stack),(branch,j,kind,len(stack),len(actual))
            for c,r in zip(stack,actual):
                if j==0:
                    assert r[0] not in uuid and c[1] not in uuid.values()
                    uuid[r[0]]=c[1]
                assert (uuid[r[0]],r[1],r[2],r[3],r[4])==(c[1],faces[c[0]-1],c[2],retail_cost(c,faces),bool(c[5])),(branch,j,kind,r,c)
        assert not view['exhaust'] and not f.action_gaps and f.policy_mask==f.supported_actions
        assert not edition.checks.audit_frame(f)
        record=dict(step=j,menu=legal(f),selected=[v[1] for v in selected],physical_hand=[v[1] for v in hand],bottom=faces[draw[0][0]-1])
        proof.append(record)
        if 'command' in row:
            cmd=row['command'];a=2 if cmd.startswith('play ') else 172 if cmd=='confirm' else 179 if cmd=='undo' else 110+int(cmd.split()[1])
            assert a in legal(f)
            old=f;f=step(s,f,a)
            assert not edition.checks.audit_transition(old,a,f)
            record.update(original=cmd,action=a)
    capture.campaign.write(p/f'PAIRED_{branch}.json',dict(signature=edition.interface_signature().state_sha256,retail=capture.campaign.sha(source),data=proof))
    print(branch,len(proof),proof[-1]['bottom'],flush=True)

if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:run(name)
