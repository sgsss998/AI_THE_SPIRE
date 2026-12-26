"""Identify the effect of a lethal hit using a clone with exactly one changed cause."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_death_lifecycle import horn
from ..registered_death_queue_families.barrier import ordinary
from ..death_causes import blast
from ...shop_range.followup.effects import Sequence

# These actors have no native revival, split or escape. Each family has original traces.
PLAIN={'GREMLIN_NOB','CHOSEN'}
ACTORS=PLAIN|{'TASKMASTER','CULTIST','BYRD'}
ACTOR_IDS={horn.family.MONSTERS[k]+1 for k in ACTORS}
@lru_cache
def editor():
    with TemporaryDirectory() as root:
        return horn.build(root,Path(__file__).with_name('control.cpp'),'_r7_ordinary_lethal_control')

def stable(world):
    return ordinary(world) and 2<=len(world['rows'])<=5 and world['alive'] and not world['has_horn'] and all(r['id'] in ACTORS for r in world['rows'])

def roster(w):
    return [(r['id'],r['max'],r['targetable']) for r in w['rows']]

def eligible(a,b,target):
    if not stable(a) or not stable(b) or a['steps']+1!=b['steps'] or a['turn']!=b['turn'] or a['alive']!=b['alive']+1:return
    if not 0<=target<len(a['rows']) or [r[:2] for r in roster(a)]!=[r[:2] for r in roster(b)]:return
    changed=[i for i,(x,y) in enumerate(zip(roster(a),roster(b))) if x!=y]
    victim=a['rows'][target];body=b['rows'][target];p=victim['powers']
    if changed!=[target] or not victim['targetable'] or body['targetable'] or body['hp'] or body['block']:return
    if p.get('CORPSE_EXPLOSION',0)>0 and not a['has_specimen']:return 'blast'
    if a['has_specimen'] and p.get('POISON',0)>0 and not p.get('CORPSE_EXPLOSION') and b['alive']==1:return 'specimen'
    if victim['id'] in PLAIN and not a['has_specimen'] and not p.get('CORPSE_EXPLOSION'):return 'plain'

def other_state_matches(real,control):
    a,b=horn.backend(real),horn.backend(control)
    v,w=real.observe(),control.observe()
    return (tuple(v[:993])==tuple(w[:993]) and tuple(v[1253:])==tuple(w[1253:]) and
            horn.cards(a)==horn.cards(b) and horn.card_reader().exhaust(real)==horn.card_reader().exhaust(control))

def result(before,frame,copy,eid,real,target):
    inspect=horn.family.r3.ordinary.observer().inspect
    a,b=inspect(copy),inspect(real)
    mode=eligible(a,b,target)
    if not mode or not copy.is_valid(eid):return
    if mode=='blast':
        if blast.receipt(before,frame,real,copy,target,eid):return mode
        return
    if not editor().counterfactual(copy,copy.steps,target,mode=='specimen') or not copy.step(eid):return
    c=inspect(copy)
    if not stable(c) or c['steps']!=b['steps'] or not other_state_matches(real,copy):return
    rc=horn.moves(horn.backend(copy));rr=horn.moves(horn.backend(real))
    if rc['ai']!=rr['ai'] or rc['shuffle']!=rr['shuffle']:return
    for j,(x,y) in enumerate(zip(c['rows'],b['rows'])):
        if j==target and mode=='plain':
            if (not x['targetable'] or x['hp']<=0 or x['max']-x['hp']<a['rows'][j]['hp'] or
                dict(x,hp=0,targetable=False)!=y):return
        elif mode=='specimen' and y['targetable']:
            expect=dict(x['powers'])
            expect['POISON']=expect.get('POISON',0)+b['rows'][target]['powers'].get('POISON',0)
            if dict(x,powers=expect)!=y:return
        elif x!=y:return
    if mode=='plain':
        if rc['card']==rr['card'] and blast.counter().same_streams(real,copy):return mode
    else:
        # The original calls cardRandomRng even when there is only one possible recipient.
        stream=Sequence(rc['card']);stream.integer(1)
        if tuple(rr['card'])==stream.state():return mode

def same_projection(before,now):
    return stable(before) and stable(now) and roster(before)==roster(now)
