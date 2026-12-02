"""Bind the original discard-grid UUIDs, Soul arrivals, true returned costs and subsequent play."""
from .. import source
from ..deferred.paired import convert
from ...registered_setup_optional.paired import bind_cards
from ...fixed_hand_bottles.session import reader as fixed
from ....ordinary_pairs.horn import cards
from ....background_native.offscreen_probe import RETAIL
from . import edition,souls

def run(path):
    d=source.campaign.read(path);c=source.campaign.read(source.HERE/'CASE_524.json')
    assert d['source']==RETAIL and d['case']==source.campaign.sha(source.HERE/'CASE_524.json')
    e,s,f=source.replay(edition,c['job'],c['prefix'][:-1]);names=e._source._backend.CARD_IDS
    uuids={};log=[];landed=[];rows=d['rows']
    def advance(a):
        nonlocal f
        before=f
        assert a in source.legal(f),(a,source.legal(f))
        f=source.step(s,f,a)
        issues=edition.checks.audit_transition(before,a,f)+edition.checks.audit_frame(f)
        assert not issues,(a,issues)
    def align(wanted,why):
        if s.board.grid is None:return
        wanted=tuple(wanted)
        while s.board.pending!=wanted:
            assert len(s.board.pending)>len(wanted) and (not wanted or s.board.pending[-len(wanted):]==wanted),(why,s.board.pending,wanted)
            landed.append(dict(reason=why,instance=s.board.pending[0]))
            advance(souls.WAIT)
    def active(state):
        return [uuids[o['uuid']] for o in state['bodies'] if o['group']=='DISCARD_PILE' and not o['done'] and o['uuid'] in uuids]
    for k,r in enumerate(rows):
        w=r['witness'];cmd=r['command'];ui=r['screen'];v=f.state.vector
        h,discard,draw=cards(e)[:3];selected=()
        if ui=='HAND_SELECT':
            order=e._raw.hand_order
            selected=tuple(h[i] for i in order.selected);h=tuple(h[i] for i in order.remaining)
            bind_cards(uuids,selected,w['selected'],names,False)
        if ui=='GRID':
            assert s.board.grid is not None
            assert [x['uuid'] for x in r['menu']['cards']]==[z[0] for z in w['discard']]
            indices={z[0]:j for j,z in enumerate(w['discard'])}
            mark=[indices[x] for x in w['selected_grid']]
            assert mark==([] if s.board.first<0 else [s.board.first])
            if r.get('souls'):align(active(r['souls']),'retail decision '+str(k))
            assert [a for a in source.legal(f) if a!=souls.WAIT]==list(range(110,110+len(discard)))
            assert souls.decode(f.state.vector)==(s.board.pending,s.board.first)
            assert r['menu']['num_cards']==2 and not r['menu']['confirm_up'] and 'choose' in r['rights']
        for key,pile in [('hand',h),('discard',discard),('draw',draw),('exhaust',fixed().exhaust(e._source._env))]:
            bind_cards(uuids,pile,w[key],names,k==0)
        assert (w['hp'],w['block'],w['energy'],w['enemies'][0]['hp'])==(v[0],v[900],v[901],v[994])
        assert not f.action_gaps and f.policy_mask==f.supported_actions and s.real_action_mask(frame_id=f.frame_id)==f.supported_actions
        log.append(dict(command=cmd,screen=ui,legal=source.legal(f),selected_grid=s.board.first,costs=[(x[1],x[4]) for x in h],energy=w['energy']))
        op,*args=cmd.split()
        if op in ('stop','stop_after','delay'):continue
        if op=='landpick':
            assert d.get('timed_pick')
            align(active(d['timed_pick']),'original click on first landing')
        if op in ('grid','landpick'):
            j=int(args[0])
            if s.board.first>=0 and s.board.first!=j and d.get('souls') and d.get('trace'):
                when=next(t['frame'] for t in d['trace'] if t['event']=='set')
                prior=next((row for row in reversed(d['souls']) if row['frame']<when),None)
                if prior:align(active(prior),'before original setCostForTurn')
            a=110+j
        else:a=convert(cmd)
        assert a is not None,cmd
        advance(a)
    return dict(signature=edition.interface_signature().state_sha256,retail=source.campaign.sha(path),uuid_to_instance=uuids,
                observations=log,natural_landings=landed,original_jar=RETAIL)

if __name__=='__main__':
    import traceback
    failures=[]
    for p in sorted(edition.HERE.glob('GRID_*.json')):
        try:out=run(p);source.campaign.write(edition.HERE/p.name.replace('GRID','PAIR'),out);print(p.name,'matched',flush=True)
        except Exception:
            failures.append(dict(file=p.name,trace=traceback.format_exc()))
            print(p.name,failures[-1]['trace'].splitlines()[-1],flush=True)
    source.campaign.write(edition.HERE/'COMPARISON_ERRORS.json',failures)
