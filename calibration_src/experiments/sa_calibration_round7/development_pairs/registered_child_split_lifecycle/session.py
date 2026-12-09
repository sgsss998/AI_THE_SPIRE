"""Use the existing original-order projection and enable only independently checked physical bindings."""
from dataclasses import replace
from ..following_combat.session import decision_pages
from ..registered_three_shapes.position import read
from ..retail_combat.retained_split import retained_menu
from . import lineage as life

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);back=pages._backing;prior=pages._publish
    if pages._source is not None or getattr(pages,'_large_slime_life',False):raise ValueError('Fresh slime-boundary session required')
    sample=None;active=None
    def publish(frame):
        nonlocal sample,active
        before=pages._source;old_sample,sample=sample,None;old_active,active=active,None
        boss=getattr(pages,'_split_boss_row',None);out=prior(frame)
        raw=back._raw;v=frame.state.vector
        if (frame.done or frame.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or raw is not back._source._current
                or raw.engine_steps!=frame.engine_steps or v[993:1253]!=raw.raw_base[993:1253]):return out
        rows=life.ROWS(v);ids=tuple(row[0] for row in rows)
        if ids==life.BEFORE:
            retained=retained_menu(back,frame) if raw.hand_order.active else None
            sample=(frame,read(back),bool(retained and len(retained[1])==1))
            return out
        if ids not in life.AFTER or before is None:return out
        side=life.AFTER.index(ids);env=back._source._env
        w=life.boss.battle.r3.ordinary.observer().inspect(env)
        if not life.geometry(rows,w,frame.engine_steps,side):return out
        action=getattr(pages,'_last_action',None)
        if old_sample and before is old_sample[0]:
            active=life.birth(before,frame,action,old_sample[1],boss,side,old_sample[2])
        elif old_active and old_active.side==side and old_active.floor==v[3] and old_active.size==rows[2*side][2]:
            # A further slain child is a separate death event with its own relic/queue consequences.
            old=life.ROWS(before.state.vector)
            if tuple(z[6] for z in rows)==tuple(z[6] for z in old):active=old_active
        if not active:return out
        # The earlier physical mapper may already own this exact five-slot order.
        # Override its retired parents' data and use one reverse map only.
        mark=getattr(back,'_r7_native_slimes',None)
        if mark is not None:
            if side!=1:return out
            back._r7_native_slimes=replace(mark,boss=active.boss,acid=active.parent)
            back._r7_following_split=None
        else:back._r7_following_split=active
        if (frame.action_gaps or frame.policy_mask!=frame.supported_actions or
                out.action_gaps not in ((),('death_boundary_unknown',))):return out
        dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
        if not life.boss.battle.checked_bindings(frame,raw,env,dead,False):return out
        pages.phase=life.boss.battle.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._large_slime_life=True
    return owner
