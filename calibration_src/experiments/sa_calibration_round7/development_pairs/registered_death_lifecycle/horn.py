"""Separate the on-death Horn effect by replaying the physical input on an otherwise identical private copy."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from ...ordinary_pairs import horn, horn_shuffle
from ..registered_sentry_boundary.source import moves
from ..fixed_hand_bottles.session import reader as card_reader
from ...combat_edges.last_stops.choices.session import cards
from ..registered_enemy_exits.session import build
from ...death_family import session as family

@lru_cache
def editor():
    with TemporaryDirectory() as t:return build(t,Path(__file__).with_name('control.cpp'),'_r7_death_causal_control')

def backend(env):return SimpleNamespace(_source=SimpleNamespace(_env=env))
def ordinary(w):
    return (w['in_battle'] and w['undecided'] and not w['over'] and w['input']==1 and 0<w['alive']
            and not any(w[k] for k in ('queue','card_queue','end_queued','turn_ended','has_specimen'))
            and w['physical_order']==list(range(len(w['rows'])))
            and not any(m[k] for m in w['rows'] for k in ('half_dead','escaping','will_escape')))

def result(e,raw,real):
    clone,view,eid,target=raw
    sample=family.r3.ordinary.observer()
    a=sample.inspect(clone);b=sample.inspect(real)
    if (not ordinary(a) or not ordinary(b) or not (a['has_horn'] and b['has_horn'])
            or a['turn']!=b['turn'] or real.steps!=clone.steps+1 or a['alive']!=b['alive']+1
            or not 0<=target<len(a['rows']) or [x['id'] for x in a['rows']]!=[x['id'] for x in b['rows']]):return False
    newly=[j for j,(x,y) in enumerate(zip(a['rows'],b['rows'])) if x['targetable'] and not y['targetable']]
    if newly!=[target] or b['rows'][target]['hp']!=0 or not clone.is_valid(eid):return False
    if not editor().turn_off_horn(clone,clone.steps) or not clone.step(eid):return False
    ctrl=sample.inspect(clone)
    if (not ordinary(ctrl) or ctrl['has_horn'] or ctrl['rows']!=b['rows'] or ctrl['alive']!=b['alive']
            or tuple(real.observe()[:17])!=tuple(clone.observe()[:17])):return False
    v,w=real.observe(),clone.observe()
    # HP, block, turn, all player combat statuses and all enemy statuses must be identical.
    if v[901]!=w[901]+1 or tuple(v[898:901])!=tuple(w[898:901]) or v[902]!=w[902] or tuple(v[917:1253])!=tuple(w[917:1253]):return False
    actual=backend(real);other=backend(clone)
    if card_reader().exhaust(real)!=card_reader().exhaust(clone):return False
    hand,discard,draw=cards(actual)[:3];h,d,p=cards(other)[:3];rng=moves(actual);baseline=moves(other)
    if rng['ai']!=baseline['ai'] or rng['card']!=baseline['card']:return False
    if p:
        return hand==h+p[-1:] and discard==d and draw==p[:-1] and rng['shuffle']==baseline['shuffle']
    if not d:return False
    order,end=horn_shuffle.deck(d,tuple(baseline['shuffle']))
    return hand==h+order[-1:] and not discard and draw==order[:-1] and tuple(rng['shuffle'])==end

def same_lifecycle(before,after):
    return (ordinary(before) and ordinary(after) and before['alive']==after['alive']
            and [(m['id'],m['max'],m['targetable']) for m in before['rows']]==
                [(m['id'],m['max'],m['targetable']) for m in after['rows']])

def continues(copy,eid,real):
    sample=family.r3.ordinary.observer()
    if not same_lifecycle(sample.inspect(copy),sample.inspect(real)) or not copy.is_valid(eid):return False
    if not editor().turn_off_horn(copy,copy.steps) or not copy.step(eid) or copy.steps!=real.steps:return False
    basal=sample.inspect(copy);actual=sample.inspect(real)
    if not actual['has_horn'] or basal['has_horn'] or dict(basal,has_horn=True)!=actual:return False
    a,b=backend(real),backend(copy)
    return (tuple(real.observe())==tuple(copy.observe()) and cards(a)==cards(b)
            and card_reader().exhaust(real)==card_reader().exhaust(copy) and moves(a)==moves(b))
