"""Route a partially bound Bonfire menu to the original-rule sacrifice handler."""
from experiments.action193_grid.session import witness
from experiments.wing_removal_640.session import current_deck

from ..opening_edges.shrine.session import TIERS, DOLL, HEALING, CIRCLET


def install(engine):
    source = engine._source
    previous = source._capture

    def capture():
        raw = previous()
        page = source.grid_page
        if (page is None or page.source_kind != "bonfire_basic" or source.previous_origin != "map"
                or len(page.allowed) == len(page.grid.options)):
            return raw
        v = raw.raw_base
        held = set(v[32:112:2])
        if (v[4:9] != (1,20,4,0,3) or v[26:29] != (8,1,0) or any(v[17:22])
                or held & (HEALING|{DOLL,CIRCLET}) or raw is not source._current):
            return raw
        live = witness().describe(source._env)
        cards = current_deck(engine)
        slots = page.grid.options
        if (not live["active"] or (live["task"],live["required"],live["selected"]) != (8,1,0)
                or live["steps"] != raw.engine_steps or len(slots) != len(live["rows"])
                or any(name not in TIERS or source._backend.CARD_IDS[cards[pos][0]-1] != name
                       or cards[pos][1] != up or tuple(row) != (cards[pos][0]-1, bool(up), pos)
                       for (name,up,pos),row in zip(slots,live["rows"],strict=True))):
            return raw
        # The legacy one-click screen would take ownership before the existing
        # original-rule handler can expose the two event prompts and all cards.
        source.grid_page = None
        return raw

    source._capture = capture
    return engine
