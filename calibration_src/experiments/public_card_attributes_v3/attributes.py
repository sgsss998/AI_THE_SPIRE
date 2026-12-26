"""Offline four-slot partial-information experiment; not the active S contract.

Only public-cost tokens and the reviewed visible base-number branches are read.
Underlying native cost, cost_for_turn, misc, UUID, diagnostics and hidden order
are deliberately outside the input projection. Source authentication belongs to
run_experiment's pinned archive adapter; these pure functions are not a seal.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Mapping

SCHEMA = 'public-card-attributes-v3-experiment-1'
WIDTH = 4
M01_SOURCE_SHA256 = 'a8aa455b0f2dad3593e1f03ae0a814ab9219d608d3398c76af77a18a75bcdd4b'
M01_FINAL_OBSERVATION = 'native_1794843830365_941696056665875:capture:8'
COMBAT_KNOWN, DISPLAY_KNOWN, SPECIAL_KNOWN, FREE_KNOWN, FREE_TRUE = 1, 2, 4, 8, 16
PROJECT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = PROJECT / 'contracts/cards.json'
REGISTRY_BYTES = REGISTRY_PATH.read_bytes()
REGISTRY_SHA256 = hashlib.sha256(REGISTRY_BYTES).hexdigest()
REGISTRY = {r['native_id']: r for r in json.loads(REGISTRY_BYTES)['cards']}
SPECIAL = {'Glass Knife': ('base_damage', 'is_damage_modified'),
           'Rampage': ('base_damage', 'is_damage_modified'),
           'RitualDagger': ('base_damage', 'is_damage_modified'),
           'Genetic Algorithm': ('base_block', 'is_block_modified')}

class ProjectionError(ValueError): pass

def require(ok, reason):
    if not ok: raise ProjectionError(reason)

def exact_int(value, low, high, name):
    require(type(value) is int and low <= value <= high, 'invalid '+name)
    return value

@dataclass(frozen=True)
class Attributes:
    combat_cost: int | None = None
    displayed_cost: int | None = None
    special_data: int | None = None
    free_once: bool | None = None

    def __post_init__(self):
        for name in ('combat_cost','displayed_cost'):
            v=getattr(self,name)
            if v is not None: exact_int(v,-1,127,name)
        if self.special_data is not None: exact_int(self.special_data,-32768,32767,'special_data')
        require(self.free_once is None or type(self.free_once) is bool,'invalid free_once')
        if self.combat_cost == -1 and self.displayed_cost is not None:
            require(self.displayed_cost == -1,'X cost cannot display numeric zero')
        if self.displayed_cost == -1 and self.combat_cost is not None:
            require(self.combat_cost == -1,'X display requires X combat cost')
        if self.free_once is True and self.displayed_cost is not None:
            require(self.displayed_cost in (-1,0),'free-once contradicts positive displayed cost')

    def encode(self):
        flags=0
        for name,bit in [('combat_cost',COMBAT_KNOWN),('displayed_cost',DISPLAY_KNOWN),('special_data',SPECIAL_KNOWN),('free_once',FREE_KNOWN)]:
            if getattr(self,name) is not None: flags |= bit
        if self.free_once is True: flags |= FREE_TRUE
        return (self.combat_cost if self.combat_cost is not None else 0,
                self.displayed_cost if self.displayed_cost is not None else 0,
                self.special_data if self.special_data is not None else 0, flags)


def decode(slots):
    require(type(slots) in (tuple,list) and len(slots)==4,'exact four slots required')
    a,b,c,f=slots
    exact_int(f,0,31,'known bits')
    require(not f & FREE_TRUE or bool(f & FREE_KNOWN),'free true without free known')
    for value,bit,name in [(a,COMBAT_KNOWN,'combat'),(b,DISPLAY_KNOWN,'display'),(c,SPECIAL_KNOWN,'special')]:
        require(type(value) is int,'integer '+name+' slot required')
        require(bool(f & bit) or value==0,'unknown slot must be canonical zero')
    return Attributes(a if f & COMBAT_KNOWN else None,b if f & DISPLAY_KNOWN else None,
                      c if f & SPECIAL_KNOWN else None,bool(f & FREE_TRUE) if f & FREE_KNOWN else None)

@dataclass(frozen=True)
class HistoryFacts:
    """Explicit public-history knowledge; not a generic live authentication token."""
    observation_id: str
    area: str
    slot: int
    native_id: str
    upgrades: int
    combat_cost: int | None
    free_once: bool | None
    source_sha256: str
    basis: str


def project_native_hand_card(card: Mapping, *, observation_id: str, slot: int,
                             history: HistoryFacts | None = None):
    require(type(card) is dict,'native card object required')
    require(type(observation_id) is str and bool(observation_id),'observation binding required')
    exact_int(slot,0,9,'hand slot')
    cid=card.get('id');up=card.get('times_upgraded')
    require(type(cid) is str and cid in REGISTRY,'exact native ID required; aliases forbidden')
    exact_int(up,0,1,'supported upgrades')
    evidence=[];combat=display=special=free=None
    public=card.get('public_cost')
    visible=False
    if public is None:
        evidence.append('public_cost_missing')
    else:
        require(type(public) is dict and public.get('schema')=='public-card-cost-v1','wrong public-cost schema')
        require(type(public.get('available')) is bool,'public availability must be bool')
        visible=public['available']
        if not visible:
            evidence.append('cost_icon_not_verified_available; no free inference')
        else:
            text=public.get('text')
            require(type(text) is str,'visible token must be a string')
            if text=='X':
                combat=display=-1;evidence.append('public X => combat X; free flag remains unknown')
            else:
                require(re.fullmatch(r'0|[1-9][0-9]*',text) is not None,'unsupported cost token')
                display=exact_int(int(text),0,127,'displayed cost')
                evidence.append('native public_cost.text')
                if display>0:
                    free=False;evidence.append('positive visible cost excludes freeToPlayOnce')
            # This gate proves a visible stable-hand face for the native producer.
            # Only the reviewed D/B base-render branch may expose specialData.
            if cid in SPECIAL:
                key,flag=SPECIAL[cid]
                modified=card.get(flag)
                if type(modified) is not bool:
                    evidence.append('base-render-branch flag missing or invalid')
                elif modified:
                    evidence.append('render uses modified number; base special remains unknown')
                else:
                    value=card.get(key)
                    if type(value) is not int:
                        evidence.append('rendered base value missing or invalid')
                    else:
                        exact_int(value,0,32767,'rendered base')
                        if cid=='Glass Knife':
                            base=12 if up else 8
                            require(value<=base,'Glass Knife base exceeds reviewed loss-only branch')
                            special=base-value
                        elif cid=='Rampage':
                            require(value>=8,'Rampage base below reviewed origin')
                            special=value-8
                        else:
                            special=value
                        evidence.append('reviewed visible '+key+' -> '+cid+' specialData')
    if history is not None:
        require(type(history) is HistoryFacts,'typed public history required')
        require((history.observation_id,history.area,history.slot,history.native_id,history.upgrades)==
                (observation_id,'hand',slot,cid,up),'history is stale/cross-frame/wrong public card slot')
        require(history.source_sha256==M01_SOURCE_SHA256 and history.observation_id==M01_FINAL_OBSERVATION and
                history.native_id=='Dash' and history.upgrades==0 and history.slot==2 and
                history.combat_cost is None and history.free_once is True and
                history.basis=='pinned-M01-public-Setup-selection-insertion-redraw','unreviewed history basis')
        if history.combat_cost is not None:
            exact_int(history.combat_cost,-1,127,'historical combat cost')
            require(combat is None or combat==history.combat_cost,'history contradicts visible X')
            combat=history.combat_cost
        if history.free_once is not None:
            require(type(history.free_once) is bool,'historical free flag must be bool')
            require(free is None or free==history.free_once,'history contradicts positive visible fee')
            free=history.free_once
        evidence.append(history.basis)
    attrs=Attributes(combat,display,special,free)
    return {'schema':SCHEMA,'native_id':cid,'compact_id':REGISTRY[cid]['compact_id'],'upgrades':up,
            'observation_id':observation_id,'public_location':{'area':'hand','slot':slot},
            'slots':attrs.encode(),'evidence':evidence,'source_authentication':'external pinned archive adapter required',
            'training_eligible':False,'native_fidelity_certified':False}
