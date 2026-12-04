"""Retain all verified physical Nightmare choices during the living boss's first form."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...deep_state.historical_routes.current.build_paths.late_branches import session as picker
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
TAG='+nightmare-before-awakened-rebirth-v1'
def attach(owner):
    node=owner
    while not isinstance(node,picker.FAMILY.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','owner','_owner','base') if k in vars(node)),None)
        if node is None:raise ValueError('Missing combat decision owner')
    pages=node.pages;previous=pages._publish
    if pages._source is not None:raise ValueError('Install before reset')
    def publish(f):
        before=pages._source;out=previous(f);v=f.state.vector
        if (before is None or f.done or f.page!=picker.picker.HAND_PAGE or f.action_gaps or f.policy_mask!=f.supported_actions
            or out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions) or before.state.vector[3:10]!=v[3:10]):return out
        engine=pages._backing;m=engine._remaining_menu;slots=picker.selection(engine,m)
        if slots is None or m.raw.raw_base[993:1253]!=v[993:1253]:return out
        ranks=m.layout.ranks();allowed=set(range(110,110+len(m.layout.remaining)))|{105+i for i in slots}
        if m.layout.selected:allowed.update((172,179))
        if v[2683:2684+len(ranks)]!=(2,*ranks) or allowed!={i for i,b in enumerate(f.supported_actions) if b}:return out
        w=picker.FAMILY.r3.ordinary.observer().inspect(engine._source._env);rows=w['rows']
        if (tuple(x['id'] for x in rows)!=picker.companions.NAMES or w['input']!=2 or w['queue']!=1 or
                not rows[2]['targetable'] or rows[2]['powers'].get('CURIOSITY',0)<=0 or
                picker.companions.CHECK(f,w)!=([0,1],[])):return out
        pages.phase=picker.FAMILY.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner

def wrap(parent):
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(e=None):
        e=parent.make_engine() if e is None else e
        return Public(attach(parent.make_session(e)),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,('development_pairs/three_key_endgame/dream.py',))
    return SimpleNamespace(__name__=parent.__name__+'.first_form_nightmare',make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,checks=parent.checks)
