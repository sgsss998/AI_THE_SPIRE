"""Read the pre-split AI stream. Original summons roll two medium intents before the vanished Spike parent rolls."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
from ....shop_range.followup.effects import Sequence
from ...gremlin_second_summon.position import build,HERE as RNG
from ...gremlin_thieves.probe import FIELD

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,RNG/'rng.cpp','_r7_leader_rng')
def state(e):return tuple(reader().read(e._source._env)['ai'])

def corrected(mark,before,after,initial,after_words):
    if mark is None or mark.side!=0 or before[FIELD['status_vulnerable']] or after[FIELD['status_vulnerable']]:return None
    calls,a,b=initial;finish=after_words[0]-calls
    if not 4<=finish<=10:return None
    stream=Sequence((a,b,calls))
    rolls=[stream.integer(100) for _ in range(3)]
    for _ in range(finish-3):stream.next()
    fa,fb,fc=stream.state()
    if (fc,fa,fb)!=after_words:return None
    # Original SpikeSlime_L.getMove, A20, last move SPLIT: 0..29 Flame Tackle, 30..99 Lick.
    intent=(3,18,1) if rolls[2]<30 else (6,0,0)
    return replace(mark,parent=mark.parent[:7]+intent+mark.parent[10:])
