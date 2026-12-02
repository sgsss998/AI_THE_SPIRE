"""Recognize an occupied second bottle while three live Sentries await the player."""
from silent_env.observation import schema
from ..registered_battle_offer_belt import session as offer

SENTRY=schema()['enums']['MonsterId']['SENTRY']+1


def install_engine(engine):
    return engine


def install(owner):
    engine=owner.engine
    if getattr(engine,'_three_sentry_offer',False):
        return owner
    assert engine._occupied_offer_installed
    previous=engine.step

    def step(action,*,frame_id,action_version):
        with engine._lock:
            before=engine._current
            after=previous(action,frame_id=frame_id,action_version=action_version)
            if action not in (70,71) or before is None or engine._battle_offer_window:
                return after
            slot=action-70
            x,y=before.state.vector,after.state.vector
            if (x[5:8]!=(20,9,1) or x[16]!=2 or offer.old.POT.get(x[17+slot])!='SKILL_POTION'
                    or offer.old.POT.get(x[18-slot])!='COLORLESS_POTION'
                    or {offer.old.REL.get(w) for w in x[32:112:2] if w}-{'RING_OF_THE_SNAKE','SNECKO_SKULL'}
                    or not offer.old.potion_offer(before,action,after,engine._raw,engine._source._backend)):
                return after
            actors=tuple(y[993:1253])
            if (x[993:1253]!=actors or any(actors[156:]) or
                    any(actors[j]!=SENTRY or actors[j+1]<=0 or actors[j+4:j+7]!=(0,0,1) for j in (0,52,104))
                    or not offer.kernel().empty(engine._source._env)):
                return after
            choices=offer.faces(engine,after,'SKILL')
            if choices and 1<=len(offer.old.effects.extension().cards(engine._source._env)[0])<=8:
                engine._battle_offer_window=offer.Window(engine._raw,'SKILL',choices,1-slot,int(y[18-slot]),
                                                        'open',actors,certified=True)
            return after
    engine.step=step
    engine._three_sentry_offer=True
    return owner
