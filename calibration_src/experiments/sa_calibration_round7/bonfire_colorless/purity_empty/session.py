"""Retail Purity finishes immediately when playing it leaves the hand empty."""
from experiments.policy_neow_cards.session import require
from silent_env.observation import schema
from ...combat_edges.last_stops.choices.session import cards
PURITY=schema()['enums']['CardId']['PURITY']+1

def automatic(e,before,aid,f):
    if not before or not 0<=aid<10 or before.done or f.done or before.page!=f.page or f.page!='DELEGATED':
        return False
    v,w=before.state.vector,f.state.vector
    if (v[5:8]!=(20,9,1) or w[3:10]!=v[3:10] or v[1253+6*aid]!=PURITY or
        sum(bool(v[1253+6*i]) for i in range(10))!=1 or any(w[1253+6*i] for i in range(10)) or
        f.engine_steps!=before.engine_steps+1 or any(f.supported_actions)):
        return False
    raw=e._raw;c=e._source._env
    if raw is not e._source._current or c.steps!=f.engine_steps or raw.engine_steps!=c.steps:return False
    meta=raw.choice_metadata;r=meta['selection']; hand=raw.hand_order
    return (raw.packet_sha256==meta['packet_sha256'] and r['task_name']=='EXHAUST_MANY' and
            r['combat_select_active'] and r['multi_task'] and r['input_state']==2 and r['pick_count'] in (3,5) and
            hand.active and not hand.remaining and not hand.selected and not meta['choices'] and not cards(e)[0] and
            not raw.bindings and [i for i,x in enumerate(raw.backend_mask) if x]==[145] and c.is_valid(145))

def install(e):
    prior=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            before=e._current
            f=prior(a,frame_id=frame_id,action_version=action_version)
            if not automatic(e,before,a,f):return f
            raw=e._raw;core=e._source._env
            require(core.step(145) and core.steps==raw.engine_steps+1,'Empty Purity did not finish exactly once')
            new,end=e._refresh(raw,145)
            require(not new.choice_metadata['selection']['combat_select_active'] or new.choice_metadata['selection']['task_name']!='EXHAUST_MANY',
                    'Empty Purity reopened its own hand')
            e._purity_empty_receipt=dict(raw_step=raw.engine_steps,settled_step=new.engine_steps,physical_hand=0,internal_action=145,additional_user_inputs=0)
            return end
    e.step=advance
    return e
