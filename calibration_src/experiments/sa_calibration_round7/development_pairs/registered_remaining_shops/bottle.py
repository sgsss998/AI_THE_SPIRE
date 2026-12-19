"""Certify the mandatory Bottled Lightning picker using its physical grid, permanent deck and an empty belt."""
from dataclasses import replace
from experiments.public_shop.session import row_at
from ...shop_extra import session as bottle
from ..registered_shop_frontiers import source

PAGE='SHOP_BOTTLE_SKILL'

def install(engine):
    return engine

def project(frame,engine):
    if frame.page!=PAGE or frame.action_gaps!=(source.GAP,) or frame.done:return frame
    inner=engine._inner
    provider=inner._core._session
    raw=provider._current
    if (raw is not engine._raw or raw is not engine._source._current or raw.engine_steps!=frame.engine_steps
            or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256')):return frame
    v=frame.state.vector
    if v[5:9]!=(20,4,0,1) or not 1<=v[16]<=5 or any(v[17:17+int(v[16])]):return frame
    if set(v[32:112:2]) & bottle.BOTTLES!={bottle.LIGHTNING}:return frame
    physical=bottle.witness().describe(engine._source._env)
    if (not physical['active'] or physical['task']!=7 or physical['selected'] or physical['required']!=1
            or physical['steps']!=frame.engine_steps):return frame
    cards=[c for c in raw.storage_state.blocks['deck'] if c['id'] is not None]
    skills={i for i,c in enumerate(cards) if bottle.CARD_TYPES[str(c['id'])]=='SKILL'}
    positions=tuple(provider.bottle_rows)
    if not skills or positions!=tuple(sorted(positions,reverse=True)) or {i for i,_ in positions}!=skills:return frame
    enabled={i for i,x in enumerate(frame.supported_actions) if x}
    if enabled!=set(range(110,110+len(skills))) or set(inner._commands)!=enabled:return frame
    bindings={b.simulator_id for b in raw.bindings if b.operation=='shop_bottle_skill'}
    if bindings!={81+j for _,j in positions} or len(bindings)!=len(skills):return frame
    for i,(pos,slot) in enumerate(positions):
        card=cards[pos]
        if (inner._commands[110+i]!=('bottle',slot,pos) or tuple(physical['rows'][slot])!=(card['id'],int(card['upgraded']),pos)
                or row_at(v,i)[1:3]!=(card['id']+1,int(card['upgraded']))):return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
