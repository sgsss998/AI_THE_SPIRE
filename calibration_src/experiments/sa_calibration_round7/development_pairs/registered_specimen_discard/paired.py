"""Translate each original physical click and compare objects, two live monsters and the retained corpse frame by frame."""
from . import source,session,edition,original
from ..fixed_hand_bottles.session import reader
from ..bowl_doll_followups import paired as assets
from ...background_native.offscreen_probe import RETAIL
from ...event_results.session import deck

def sigcard(objects,names):
    return [[names[k-1],up,uid,cost] for k,uid,up,_,cost,*_ in objects]

def check(label):
    path=source.HERE/f'RETAIL_{label}.json';doc=source.campaign.read(path);case,job=source.data()
    assert doc['source']==RETAIL and doc['peer']==source.campaign.sha(source.HERE/'peer.py')
    assert doc['position']==source.position() and doc['plan']==list(original.PLANS[label])
    assert doc['fixture_sources']=={p.name:source.campaign.sha(p) for p in (source.parent.HERE/'ThresholdPosition.java',source.HERE/'DiscardPosition.java',source.HERE.parent/'act_four_edits/rebirth/PickerClick.java')}
    e,s,f=source.replay(edition,job,case['prefix'][:-1]);rows=doc['rows'];names=e._source._backend.CARD_IDS
    physical={v[3]:v[2] for pile in ('hand','draw','discard','exhaust') for v in rows[0]['objects'][pile]}
    assert len(physical)==sum(len(rows[0]['objects'][p]) for p in ('hand','draw','discard','exhaust'))
    errors={r['at']:r['error'] for r in doc['errors']}
    buttons=[];hits=[]
    for j,row in enumerate(rows):
        v=f.state.vector;native=row['objects'];hold=session.cards(e);hand=hold[0]
        assert list(v[:3])==row['stats'] and (v[901],v[902]+1)==(row['energy'],row['turn'])
        assert [[assets.native_relic(k),count-1] for k,count in session.relics(v)]==row['relics']
        raw=session.split_boss.ROWS(v)
        assert raw[1][0]==session.split_boss.PARENT and raw[1][2]==150
        assert [(x[1],x[2],x[3],bool(x[6])) for x in raw[:3]]==[(x['current_hp'],x['max_hp'],x['block'],not x['is_gone']) for x in row['actors']]
        assert row['actors'][0]['intent']==row['actors'][2]['intent']=='ATTACK_DEBUFF'
        assert list(v[17:17+int(v[16])])==[0]*len(row['belt']) and all(z==['Potion Slot',False,False] for z in row['belt'])
        if row['screen']=='HAND_SELECT':
            layout=e._raw.hand_order;remaining=layout.remaining;selected=layout.selected
            assert raw[0][1]==39 and v[901]==1 and native['current']=='DiscardAction' and row['select_flags']=={'max_cards':1,'can_pick_zero':False}
            assert len(native['hand'])==len(remaining) and ('confirm' in row['rights'])==bool(selected)
            expected=set(range(110,110+len(remaining)))|({172,179} if selected else set())
            assert set(source.legal(f))==expected and not f.action_gaps and f.policy_mask==f.supported_actions
        else:
            remaining=tuple(range(len(hand)));selected=()
            assert not f.action_gaps and f.policy_mask==f.supported_actions
        piles=[('hand',[hand[n] for n in remaining]),('discard',hold[1]),('draw',hold[2]),('exhaust',reader().exhaust(e._source._env))]
        if row['screen']=='HAND_SELECT':piles.append(('selected',[hand[n] for n in selected]))
        assert [[names[k-1],up] for k,up in deck(v)]==[c[:2] for c in native['master']]
        for kind,objects in piles:
            got=sigcard(objects,names)
            actual=[[c[0],c[1],c[3],c[4]] for c in native[kind]]
            assert got==actual,(label,j,kind,got,actual)
            assert all(physical[c[3]]==c[2] for c in native[kind])
        assert not edition.checks.audit_frame(f)
        label_at=row.get('label')
        if label_at is None:continue
        op=label_at.split()[0]
        if j in errors:
            assert op in ('invalidcancel','invalidconfirm') and (173 if op=='invalidcancel' else 172) not in source.legal(f)
            assert 'Invalid command:' in errors[j];buttons.append(dict(cmd=row['command'],rejected=errors[j]));continue
        if op=='play':a=11
        elif op=='confirm':a=172
        elif op=='undo':a=179
        else:
            uid=int(label_at.split()[1]);position=next(j for j,n in enumerate(remaining) if hand[n][1]==uid)
            a=110+position
            assert row['command'].split()[-1]==str(position)
        prior=f;f=source.step(s,f,a)
        assert not edition.checks.audit_transition(prior,a,f)
        buttons.append(dict(cmd=row['command'],action=a))
    at=rows[-1]['objects'];final=[z[3] for z in at['discard'][-2:]]
    assert final[-1]==17 and rows[0]['actors'][0]['current_hp']-rows[-1]['actors'][0]['current_hp']==12
    return dict(label=label,frames=len(rows),original=source.campaign.sha(path),decisions=buttons,discarded_id=final[0],
                four=[x[:4] for x in rows[1]['objects']['hand']],final_hand_ids=[v[3] for v in at['hand']])

def run():
    samples=[check(label) for label in original.PLANS]
    data=dict(signature=edition.interface_signature().state_sha256,branches=samples,frame_count=sum(x['frames'] for x in samples))
    source.campaign.write(source.HERE/'PAIRED.json',data);print(data['frame_count'],flush=True)
if __name__=='__main__':run()
