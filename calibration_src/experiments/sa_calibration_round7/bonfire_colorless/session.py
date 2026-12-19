"""Widen only an existing, physically bound Bonfire sacrifice grid without adding extra input."""
from dataclasses import replace
import json
from pathlib import Path
from experiments.action193_grid.session import witness
from experiments.policy_grid_integration.session import ALLOWED_RELICS, BASIC_NAMES
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck, NEVER_REMOVE
from silent_env.canonical_choices import ActionBinding
from ..opening_edges.shrine.session import TIERS

NATIVE = json.loads(Path(__file__).with_name('RETAIL_CARDS.json').read_bytes())['cards']
COLORLESS = {name for name,card in NATIVE.items() if '.colorless.' in card['source_class']}
RARITY = {**TIERS, **{name:card['tier'] for name,card in NATIVE.items()}}
SAFE_TIERS = {'basic', 'common', 'uncommon', 'rare'}

def examine(engine, raw, page):
    source = engine._source
    if (not page or page.source_kind != 'bonfire_basic' or source.previous_origin != 'map' or raw is not source._current
            or raw.raw_base[4:9] != (1,20,4,0,3) or raw.raw_base[26:29] != (8,1,0) or any(raw.raw_base[17:22])):
        return None
    carried = {int(value)-1 for value in raw.raw_base[32:112:2] if value}
    if not carried <= ALLOWED_RELICS:
        return None
    slots = page.grid.options
    names = source._backend.CARD_IDS
    if (page.grid.pending is not None or page.grid.task != 'remove' or not any(name in COLORLESS for name,_,_ in slots)
            or any(RARITY.get(name) not in SAFE_TIERS for name,_,_ in slots)):
        return None
    cards = current_deck(engine)
    if any(card[3] for card in cards):
        return None
    expected = tuple((names[c-1],up,i) for i,(c,up,_,_) in enumerate(cards) if names[c-1] not in NEVER_REMOVE)
    original = tuple(i for i,(name,_,_) in enumerate(slots) if name in BASIC_NAMES)
    live = witness().describe(source._env)
    if (slots != expected or page.allowed != original or live['steps'] != raw.engine_steps
            or not live['active'] or (live['task'],live['required'],live['selected']) != (8,1,0)
            or tuple(map(tuple,live['rows'])) != tuple((cards[pos][0]-1,bool(up),pos) for _,up,pos in slots)
            or [b.policy_id for b in raw.bindings] != [110+j for j in original]
            or {i for i,on in enumerate(raw.backend_mask) if on} != set(range(81,81+len(slots)))):
        return None
    return cards

def expected_health(tier, hp, maximum):
    if tier == 'rare':
        maximum += 10
    if tier in ('rare','uncommon'):
        hp = maximum
    if tier == 'common':
        hp = min(hp+5,maximum)
    return hp,maximum

def install(engine):
    source, inner = engine._source, engine._inner
    capture, after_confirm = source._capture, inner._after_confirm
    bound = None

    def extended_capture():
        nonlocal bound
        raw = capture()
        page = source.grid_page
        cards = examine(engine,raw,page)
        if cards is None:
            return raw
        rows = tuple(range(len(page.grid.options)))
        links = tuple(ActionBinding(110+i,81+i,'grid_commit_backing_card',i) for i in rows)
        source.grid_page = replace(page,allowed=rows)
        source._current = replace(raw,bindings=links)
        bound = (raw.engine_steps,page.grid.options,cards)
        return source._current

    def settle(parent, preview, selected):
        nonlocal bound
        page = inner._page
        if (not bound or not page or page.source_kind != 'bonfire_basic' or page.grid.options != bound[1]
                or preview.engine_steps != bound[0] or parent.engine_steps != bound[0]+1):
            return after_confirm(parent,preview,selected)
        cards = bound[2]
        bound = None
        j = page.grid.pending
        name,_,pos = selected
        require(j is not None and page.grid.options[j]==selected, 'Bonfire selection lost its physical row')
        v,w = preview.state.vector,parent.state.vector
        hp, mx = expected_health(RARITY[name],*v[:2])
        require(parent.page=='DELEGATED' and w[:3]==(hp,mx,v[2]) and w[6]==5 and w[16:22]==v[16:22]
                and w[23:26]==v[23:26] and w[32:112]==v[32:112] and current_deck(engine)==cards[:pos]+cards[pos+1:],
                'Bonfire physical removal, healing, pocket or relics disagree with the original')
        # The legacy renderer checks the map and deck before publishing the result, assuming HP does not change.
        # Pass it the independently verified post-heal HP while retaining its occurrence, drop and page checks.
        checked = replace(preview,state=replace(preview.state,vector=(hp,mx,*v[2:])))
        return after_confirm(parent,checked,selected)

    source._capture = extended_capture
    inner._after_confirm = settle
    return engine
