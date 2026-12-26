from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_ordinary_lethal import causal as old
from ..registered_turn_casualties import causal as turn
from ...shop_range.followup.effects import Sequence
horn=old.horn
@lru_cache
def editor():
    with TemporaryDirectory() as root:return horn.build(root,Path(__file__).with_name('toxin.cpp'),'_r7_turn_toxin_control')
def actors(w):
    return (turn.ordinary(w) and not w['has_horn'] and not w['has_specimen'] and w['alive'] and
            all(m['id']=='SPIKER' or m['id']=='EXPLODER' and not m['targetable'] for m in w['rows']))
def victim(a,b):
    if (not actors(a) or not actors(b) or a['alive']!=b['alive']+1 or b['turn']!=a['turn']+1 or
            [r[:2] for r in old.roster(a)]!=[r[:2] for r in old.roster(b)]):return
    new=[j for j,(r,s) in enumerate(zip(a['rows'],b['rows'])) if r['targetable']!=s['targetable']]
    if len(new)!=1:return
    j=new[0];m=a['rows'][j]
    if not m['targetable'] or b['rows'][j]['hp'] or not 0<m['hp']<=m['powers'].get('POISON',0):return
    if any(k not in ('THORNS','POISON') for z in a['rows'] if z['targetable'] for k in z['powers']):return
    return j
def rolled(initial,old_moves,final,alive):
    stream=Sequence(initial)
    for j in alive:
        before,after=old_moves[j],final['rows'][j]
        if before['move_name']!='SPIKER_SPIKE' or after['misc']!=before['misc']+1:return False
        roll=stream.integer(100)
        expected='SPIKER_CUT' if after['misc']>5 or roll<50 else 'SPIKER_SPIKE'
        if after['move_name']!=expected:return False
    return tuple(final['ai'])==stream.state()
def verify(initial,copy,eid,real):
    inspect=horn.family.r3.ordinary.observer().inspect
    a,b=inspect(copy),inspect(real);j=victim(a,b)
    if j is None or a['steps']+1!=b['steps'] or not copy.is_valid(eid):return False
    m=a['rows'][j]
    if not editor().without_poison(copy,copy.steps,j,m['hp'],m['powers']['POISON']) or not copy.step(eid):return False
    c=inspect(copy);left=horn.moves(horn.backend(real));right=horn.moves(horn.backend(copy))
    if not (actors(c) and c['turn']==b['turn'] and c['alive']==a['alive'] and old.other_state_matches(real,copy) and
            left['card']==right['card'] and left['shuffle']==right['shuffle']):return False
    for k,(r,t) in enumerate(zip(c['rows'],b['rows'])):
        if k==j:
            expected={'THORNS':m['powers'].get('THORNS',0)+2}
            if not r['targetable'] or r['hp']!=m['hp'] or r['powers']!=expected:return False
        elif r!=t:return False
    return all(rolled(initial['ai'],initial['rows'],f,[k for k,m in enumerate(w['rows']) if m['targetable']]) for f,w in [(left,b),(right,c)])
