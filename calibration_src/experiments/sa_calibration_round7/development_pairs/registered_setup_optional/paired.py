"""Match every selected UUID to the corresponding simulator instance, including identical faces."""
import sys
from . import source,edition,session,original
from ..mushroom_discard_picker.paired import retail_cost
from ..fixed_hand_bottles.session import reader
from ...background_native.offscreen_probe import RETAIL

def bind_cards(lookup,pile,native,names,first):
    assert len(native)==len(pile),(len(native),len(pile))
    for c,r in zip(pile,native):
        uid,face,level,cost,free=r
        if first:
            assert uid not in lookup and c[1] not in lookup.values()
            lookup[uid]=c[1]
        expected=(lookup[uid],face,level,cost,free)
        actual=(c[1],names[c[0]-1],c[2],retail_cost(c,names),bool(c[5]))
        assert expected==actual,(expected,actual)

def run(i,j):
    p=source.HERE;origin=p/(f'CAUSAL_LIQUID_{j}.json' if i==1504 else f'RETAIL_{i}_{j}.json')
    real=source.campaign.read(origin);job,row,actions=source.case(i)
    assert real['source']==RETAIL and (i==1504 or real['peer']==source.campaign.sha(p/'peer.py'))
    assert real['case']==source.campaign.sha(p/f'CASE_{i}.json')
    e,s,f=source.replay(edition,job,actions[:-3] if i==1504 else actions[:-1]);names=e._source._backend.CARD_IDS
    pairs=[];lookup={};aux=[]
    for k,r in enumerate(real['rows']):
        w=r['witness'];screen=r['screen'];cmd=r['command'];v=f.state.vector;rights=source.legal(f)
        piles=session.cards(e);hand,discard,draw=piles[:3];exh=tuple(tuple(c) for c in reader().exhaust(e._source._env))
        picked=()
        if screen=='HAND_SELECT':
            layout=e._inner.delegate._layout;assert f.page=='SETUP_HAND' and not r['menu']['can_pick_zero'] and r['menu']['max_cards']==1
            assert set(rights)==set(range(110,110+len(layout.remaining)))|({172,179} if layout.selected else set())
            assert ('confirm' in r['rights'])==bool(layout.selected)
            picked=tuple(hand[k] for k in layout.selected);hand=tuple(hand[k] for k in layout.remaining)
            bind_cards(lookup,picked,w['selected'],names,False)
        elif screen=='GRID':
            assert f.page=='LIQUID_MEMORIES_DISCARD' and rights==list(range(110,110+len(discard)))
            assert not r['menu']['any_number'] and r['menu']['num_cards']==1 and not r['menu']['confirm_up']
            assert [c['uuid'] for c in r['menu']['cards']]==[c[0] for c in w['discard']]
        for n,pile in [('hand',hand),('discard',discard),('draw',draw),('exhaust',exh)]:
            bind_cards(lookup,pile,w[n],names,k==0)
        assert not f.action_gaps and f.policy_mask==f.supported_actions and not edition.checks.audit_frame(f)
        assert (r['hp'],r['gold'],r['player']['block'],r['player']['energy'])==(v[0],v[2],v[900],v[901])
        actors=session.battle.r3.ordinary.rows(v)
        for enemy_idx,(m,ar) in enumerate(zip(r['actors'],actors)):
            assert (m['current_hp'],m['max_hp'],m['block'],not m['is_gone'])==(ar[1],ar[2],ar[3],bool(ar[6])),(i,k,enemy_idx,m,ar[:10])
            if m['is_gone']:
                original_powers={x['id']:x['amount'] for x in m['powers']}
                residual={key:int(ar[off]) for key,off in session.battle.STATUS.items() if ar[off]}
                if residual or original_powers:
                    aux.append(dict(step=k,slot=enemy_idx,model_powers=residual,original=original_powers))
        rec=dict(source_command=cmd,page=f.page,legal=rights,hand=[c[1] for c in hand],selected=[c[1] for c in picked],
                 draw_top=draw[-1][1] if draw else None,free_draw_top=bool(draw[-1][5]) if draw else None)
        if cmd!='stop':
            word,*args=cmd.split()
            action={'undo':179,'confirm':172,'potion':70}.get(word)
            if word in ('choose','replace'):action=110+int(args[0])
            elif word=='play':action=int(args[0])-1+(10*(1+int(args[1])) if len(args)>1 else 0)
            assert action in rights
            fb=f;f=source.step(s,f,action);assert not edition.checks.audit_transition(fb,action,f)
            rec['action']=action
        pairs.append(rec)
    result=dict(signature=edition.interface_signature().state_sha256,retail=source.campaign.sha(origin),original_jar=RETAIL,states=pairs,uuid_to_instance=lookup,non_action_corpse_power_displays=aux)
    source.campaign.write(p/f'PAIR_{i}_{j}.json',result)
    print(i,j,len(pairs),flush=True)
if __name__=='__main__':
    for pair in sys.argv[1:]:
        i,j=map(int,pair.split(':'));run(i,j)
