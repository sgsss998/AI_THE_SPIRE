"""Retain physical draw-pile links, original store control, and observed enemy-turn effects."""
from dataclasses import replace
from . import city_rewards as parent
from .opening_inventory import version
from .combat_edges.campaign_stops.enemy_turn import attach as attach_turn
from .combat_edges.campaign_stops.skills.draw_links import project as project_draw
from .deep_state.fungal_parasite.offers import attach as attach_offers
from .shop_orrery import session as orrery

TAG = "+r7-physical-draw-and-shop-v24"


def make_engine(*, neow_curse_timing="settled"):
    return orrery.install(parent.make_engine(neow_curse_timing=neow_curse_timing))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = attach_offers(attach_turn(parent.make_session(engine)))
    publish = owner._publish

    def project(frame):
        public = orrery.project(project_draw(engine, publish(frame)), engine)
        owner._public = replace(public, state=replace(public.state, state_version=public.state.state_version + TAG))
        return owner._public

    owner._publish = project
    return owner


def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, (
        "physical_draw_and_shop.py", "combat_edges/campaign_stops/enemy_turn.py",
        "combat_edges/campaign_stops/skills/draw_links.py", "deep_state/fungal_parasite/offers.py",
        "shop_orrery/session.py", "shop_orrery/kernel.py", "shop_orrery/source.cpp",
    ))
