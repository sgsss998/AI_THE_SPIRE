"""Identity and physical-cost rules for a card whose original discard animation is still running."""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from ....death_family.thief_rewards.observation.build import build

HERE=Path(__file__).resolve().parent
START=3323
MARKER=6402
WAIT=223
MAX_FLIGHTS=10

def from_append(before_discard,after_discard):
    before=tuple((r[0],r[1]) for r in before_discard)
    after=tuple((r[0],r[1]) for r in after_discard)
    if after[:len(before)]!=before or len({r[1] for r in after})!=len(after):
        raise InterfaceMismatch('Discard did not append distinct card occurrences')
    added=tuple(int(r[1]) for r in after[len(before):])
    if len(added)>MAX_FLIGHTS or any(uid<0 for uid in added):
        raise InterfaceMismatch('Cannot encode these discard animations')
    return added

def wait_next(pending):
    pending=tuple(pending)
    if not pending:raise ValueError('No discard animation is pending')
    return pending[1:]

def encode(vector,pending,selected=-1):
    ids=tuple(pending)
    if (len(ids)>MAX_FLIGHTS or len(set(ids))!=len(ids) or not -1<=selected<60 or
            any(isinstance(i,bool) or not isinstance(i,Integral) or not 0<=i<=32767 for i in ids)):
        raise InterfaceMismatch('Invalid physical discard animation identities')
    if any(vector[START:START+106]):raise InterfaceMismatch('Extended monster rows are occupied')
    data=(MARKER,len(ids),selected+1,*(i+1 for i in ids))
    return (*vector[:START],*data,*vector[START+len(data):])

def decode(vector):
    if vector[START]!=MARKER:return None
    n=int(vector[START+1]);selected=int(vector[START+2])-1
    if not 0<=n<=MAX_FLIGHTS or not -1<=selected<60 or any(vector[START+3+n:START+106]):
        raise InterfaceMismatch('Corrupt discard animation metadata')
    ids=tuple(int(i)-1 for i in vector[START+3:START+3+n])
    if len(ids)!=len(set(ids)) or any(not 0<=i<=32767 for i in ids):raise InterfaceMismatch('Invalid discard animation ID')
    return ids,selected

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'souls.cpp','_r7_live_discard_souls')

def restore_returned(env,step,pending,returned_rows):
    """Rows are the actual post-Liquid hand rows after setCostForTurn and before Soul.clearPowers."""
    ids=tuple(pending)
    rows=tuple(tuple(row) for row in returned_rows)
    if len(set(ids))!=len(ids) or len({row[1] for row in rows})!=len(rows):raise InterfaceMismatch('Ambiguous discard flight identity')
    matched=tuple(row for row in rows if row[1] in ids)
    if matched:reader().restore(env,step,matched)
    return tuple(r[1] for r in matched)
