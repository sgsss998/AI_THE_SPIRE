"""Validate the optional retain menu while the only surviving boss is between phases."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...three_key_endgame.belt import FAIRY,picker,awake,Projected,version
TAG='+awakened-paused-retain-v1'
NAMES=('CULTIST','CULTIST','AWAKENED_ONE')
def rebound(f,raw,env,w):
    if (not w['in_battle'] or not w['undecided'] or w['over'] or w['input']!=2 or not 1<=w['queue']<=4 or
        w['steps']!=f.engine_steps or w['alive'] or w['physical_order']!=[0,1,2] or
        any(w[k] for k in ('card_queue','turn_ended','end_queued','has_horn','has_specimen'))):return False
    v=f.state.vector;actors=w['rows']
    if tuple(x['id'] for x in actors)!=NAMES or any(v[993+3*52:993+5*52]):return False
    for i,m in enumerate(actors):
        z=v[993+i*52:993+(i+1)*52]
        if (m['escaping'] or m['will_escape'] or m['targetable'] or m['hp'] or m['block'] or m['half_dead']!=(i==2) or
            z[:7]!=(awake.fight.MONSTERS[m['id']]+1,0,m['max'],0,1,int(i==2),0)):return False
    if actors[2]['powers'].get('CURIOSITY') or v[1097+7]:return False
    sel=raw.choice_metadata['selection'];order=raw.hand_order
    if (not order.active or not sel['multi_task'] or not sel['combat_select_active'] or sel['task_name']!='RETAIN' or sel['pick_count']!=1 or not sel['can_pick_zero']
        or sel['can_pick_any_number'] or len(order.selected)>1 or not 1<=len(order.all)<=10 or
        len(order.all)!=len(set(order.all)) or tuple(sel['selected_original_slots_in_order'])!=order.selected):return False
    belt=[i for i,w in enumerate(v[17:22]) if w]
    if any(v[17+i]!=FAIRY for i in belt) or v[16:22]!=raw.raw_base[16:22] or any(picker.Kernel.queue(env)):return False
    physical={b.policy_id for b in raw.bindings};actions={i for i,x in enumerate(f.supported_actions) if x}
    if actions!=physical|{105+i for i in belt}:return False
    if belt:
        rights=picker.menu(f,raw)
        if not rights or rights!=({105+i for i in belt},set(),True):return False
    return awake.fight.checked_bindings(replace(f,supported_actions=tuple(i in physical for i in range(len(f.supported_actions)))),raw,env,set(range(3)),True)
def wrap(parent):
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(e=None):
        e=parent.make_engine() if e is None else e
        owner=parent.make_session(e);node=owner
        while not isinstance(node,awake.fight.r3.TransitionSession):
            node=next((vars(node)[k] for k in ('delegate','base','_owner','owner') if k in vars(node)),None)
            if node is None:raise ValueError('Missing combat owner')
        pages=node.pages;previous=pages._publish
        if pages._source is not None:raise ValueError('Install before first decision')
        def publish(f):
            before=pages._source;out=previous(f);v=f.state.vector
            if (before is None or f.done or f.page!='DELEGATED' or v[4:9]!=(3,20,9,1,7) or v[3:10]!=before.state.vector[3:10] or
                f.action_gaps or f.policy_mask!=f.supported_actions or out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions)):return out
            raw=e._raw;env=e._source._env
            if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
            if not rebound(f,raw,env,awake.fight.r3.ordinary.observer().inspect(env)):return out
            pages.phase=awake.fight.r3.phase.CLEAR
            pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
            return pages._current
        pages._publish=publish
        return Public(owner,e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,('development_pairs/act_four_edits/rebirth/session.py',))
    return SimpleNamespace(__name__=parent.__name__+'.rebirth_retain',make_engine=parent.make_engine,make_session=make_session,checks=parent.checks,interface_signature=signature)
