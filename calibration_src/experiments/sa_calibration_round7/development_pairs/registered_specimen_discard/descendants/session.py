"""Map the two new cells of a clean large-slime split using its original physical order and saved parent."""
from dataclasses import replace
from ....dome import descendants as base
from ...retail_combat.retained_split import decision_pages
from .. import session as discard
from . import move

def attach(owner,engine):
    pages=decision_pages(owner);lower=pages._publish;mark=None;seen=None
    def show(f):
        nonlocal mark,seen
        prior=pages._source;boss=getattr(pages,'_split_boss_row',None);previous=seen;seen=None
        out=lower(f);v=f.state.vector;raw=engine._raw
        if (f.done or f.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or raw is not engine._source._current or
                raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253] or any(v[17:22])):
            mark=None;return out
        held={discard.REL.get(n) for n,count in discard.relics(v)}
        if 'THE_SPECIMEN' not in held or not held<={'RING_OF_THE_SNAKE','THE_SPECIMEN','THE_BOOT'}:
            mark=None;return out
        rows=base.HOUSE.ROWS(v);ids=tuple(r[0] for r in rows)
        if ids==(base.LARGE[0],base.HOUSE.INVALID,base.LARGE[1],0,0):
            mark=None;sign=base.sign(engine,f)
            if sign==(0,) and not any(r[k] for r in rows for k in range(10,52)) and out.policy_mask==out.supported_actions and not out.action_gaps:
                seen=(f,sign[0],move.state(engine))
            return out
        if ids==(base.MEDIUM[0],base.MEDIUM[0],base.LARGE[1],base.HOUSE.INVALID,0):side=0
        else:mark=None;return out
        w=base.ordinary.r3.ordinary.observer().inspect(engine._source._env)
        if (not w['has_specimen'] or w['has_horn'] or w['steps']!=f.engine_steps or tuple(w['physical_order'])!=base.ORDERS[side]
              or w['alive']!=3 or not w['in_battle'] or not w['undecided'] or w['input']!=1
              or any(w[k] for k in ('queue','card_queue','over','end_queued','turn_ended')) or len(w['rows'])!=4
              or any((m['hp'],m['max'],m['block'],m['targetable'])!=(*r[1:4],bool(r[6])) or
                     m['powers'].get('POISON') or any(m[k] for k in ('half_dead','escaping','will_escape')) for m,r in zip(w['rows'],rows))):
            mark=None;return out
        if mark is None:
            if (not previous or previous[0] is not prior or previous[1]!=side or not boss or boss[1][0]!=base.HOUSE.PARENT or
                getattr(pages,'_last_action',None)!=170 or not prior.supported_actions[170] or f.engine_steps!=prior.engine_steps+1):return out
            born=base.lineage(prior.state.vector,v,prior,side,boss)
            mark=move.corrected(born,prior.state.vector,v,previous[2],move.state(engine))
        if mark is None or mark.side!=side or mark.floor!=v[3] or mark.size!=rows[2*side][2]:mark=None;return out
        ghost={j for j,m in enumerate(w['rows']) if not m['targetable']}
        if (len(ghost)!=1 or next(iter(ghost))!=(3 if side==0 else 1) or
                f.policy_mask!=f.supported_actions or f.action_gaps or
                not base.ordinary.checked_bindings(f,raw,engine._source._env,ghost,False)):return out
        engine._r7_following_split=mark
        pages.phase=base.ordinary.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=show
    return owner
