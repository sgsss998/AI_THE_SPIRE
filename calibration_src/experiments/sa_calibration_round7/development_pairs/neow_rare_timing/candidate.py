"""Publish a settled free rare card at the original Leave decision without advancing to the map."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from experiments.wing_removal_640.session import current_deck
from ...bonfire_offerings import Session as Projected
from ...event_results.session import deck
from ...neow.verify import load_pools
from ...opening_inventory import version

TAG='+settled-free-neow-rare-card-v1'
SOURCES=('development_pairs/neow_rare_timing/candidate.py',)
@lru_cache
def rare():
    return frozenset(load_pools()[0]['rare'])

def received(engine,before,action,after):
    if before is None or before.page!='NEOW_OFFERS' or action!=110 or after.page!='NEOW_RESULT':return after
    prior=before.state.vector;visible=after.state.vector
    if (prior[322:328]!=(9,2,2,0,0,1) or prior[3:8]!=(0,1,20,1,0) or any(prior[17:22]) or prior[22:24]!=(13,1)
            or {i for i,legal in enumerate(after.supported_actions) if legal}!={110}):return after
    raw=engine._raw
    if raw is not engine._source._current or raw.engine_steps!=after.engine_steps or raw.choice_metadata['packet_sha256']!=raw.packet_sha256:
        raise ValueError('The opening gift lacks its current physical transaction')
    state=raw.state.vector
    old=deck(prior);new=deck(state);cards=current_deck(engine)
    if (state[:6]!=prior[:6] or state[6:10]!=(5,0,10,0) or state[10:22]!=prior[10:22] or state[23:26]!=prior[23:26]
            or state[32:112]!=prior[32:112] or new[:-1]!=old or len(new)!=len(old)+1 or state[22]!=state[1763] or state[22]!=len(cards)
            or tuple((r[0],r[1]) for r in cards)!=new or any(r[3] for r in cards)
            or engine._source._backend.CARD_IDS[new[-1][0]-1] not in rare() or new[-1][1]!=0):
        raise ValueError('Unexpected acquisition in the free rare card transaction')
    values=list(visible);values[22]=values[1763]=len(new)
    values[706:898]=state[706:898]
    values[2586:2683]=[2,*[r[2] for r in cards],*[0]*(96-len(cards))]
    return replace(after,state=replace(after.state,vector=tuple(values)))

def wrap(parent):
    class Public(Projected):
        def project(self,f):
            self.last_frame=f
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        def step(self,action,**options):
            with self._lock:
                prior=self.last_frame
                after=self.delegate.step(action,**options)
                return self.project(received(self.engine,prior,action,after))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.settled_rare',make_engine=parent.make_engine,make_session=make_session,checks=parent.checks,interface_signature=signature)
