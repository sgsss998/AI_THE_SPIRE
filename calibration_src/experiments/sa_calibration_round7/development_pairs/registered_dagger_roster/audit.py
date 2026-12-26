from dataclasses import replace
from ... import timed_encounters
from ...deep_state.reptomancer_seven import audit as legacy
from ...double_split.coordinates import decode
from ...oracles.step_checks import mismatch
from . import edition
from .roster import active

def clean(f):
    if not f.state.state_version.endswith(edition.TAG) or not f.action_version.endswith(edition.TAG):
        raise ValueError('Unsigned original object mapping')
    v=f.state.vector
    if active(f.snake_roster):
        v=(*v[:edition.START],*(0,)*106,*v[edition.START+106:])
    return replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(edition.TAG),vector=v),
                   action_version=f.action_version.removesuffix(edition.TAG))

def frame(f,parent):
    result=list(parent.checks.audit_frame(clean(f)))
    book=f.snake_roster
    if not active(book):return result
    v=f.state.vector
    meta=(edition.MARKER,*(n for x in (len(book.bodies),*(p+1 for p in book.positions())) for n in edition.words(x)))
    if v[edition.START:edition.START+len(meta)]!=meta or any(v[edition.START+len(meta):edition.START+106]):
        result.append(mismatch('snake_roster_mapping',meta,list(v[edition.START:edition.START+len(meta)])))
    for i,b in enumerate(book.bodies):
        if i and book.bodies[i-1].slot>b.slot:result.append(mismatch('snake_original_order','sorted by position',i))
    for a,on in enumerate(f.supported_actions):
        addr=decode(a)
        if on and addr and (addr.target>4 or not v[993+52*addr.target+6]):
            result.append(mismatch('snake_target_is_retired','living native object',a))
    return result

def transition(b,a,n,parent):
    result=list(parent.checks.audit_transition(clean(b),a,clean(n)))
    if not(active(b.snake_roster) or active(n.snake_roster)):return result
    if b.snake_roster and n.snake_roster:
        old=b.snake_roster;new=n.snake_roster
        retained=tuple(o for o in new.bodies if o.identity<old.serial)
        if retained!=old.bodies or new.serial-old.serial not in (0,1,2) or (new.serial!=old.serial and a!=170):
            result.append(mismatch('snake_object_history','all previous objects in order',new.serial-old.serial))
        # The old snake layer returns immediately on a revised coordinate convention.
        # Audit its actual underlying storage-coordinate transition independently in this case.
        obsolete={'snake_spawn_size','snake_retired_body_disappeared'}
        if any(x['kind'] in obsolete for x in result):
            if a<0 or not b.supported_actions[a]:return result
            aid=a
            if not active(old) and (address:=decode(a)):
                slot=old.bodies[address.target].slot
                from ...double_split.coordinates import encode
                aid=encode(address.kind,address.item,slot)
            deeper=timed_encounters.timed.checks.audit_transition(b.lower,aid,n.lower)
            result=[x for x in result if x['kind'] not in obsolete]+list(deeper)
    return result
