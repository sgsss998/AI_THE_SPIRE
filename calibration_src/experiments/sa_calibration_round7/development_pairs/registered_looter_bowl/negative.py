"""Alter the physical reward identities, slots and menu permissions without modifying the source engine."""
from collections.abc import Mapping
from dataclasses import replace
from types import SimpleNamespace
from . import session,edition,capture
from ..following_combat.capture import replay

def editable(value):
    if isinstance(value,Mapping):return {k:editable(v) for k,v in value.items()}
    if isinstance(value,tuple):return tuple(editable(v) for v in value)
    return value

def run(i):
    case=capture.campaign.read(capture.HERE/f'INPUT_{i}.json')
    e,s,f=replay(edition,case['job'],case['inputs']);owner=e._inner.delegate._reward
    assert isinstance(owner,session.Purses)
    p=owner.p;raw=e._raw;out={}
    def check(name,edit):
        pkt=editable(raw.choice_metadata)
        edit(pkt)
        provider=SimpleNamespace(backend=SimpleNamespace(_current=replace(raw,choice_metadata=pkt),_backend=e._source._backend))
        try:session.verified_rows(provider,p)
        except session.Unsupported:out[name]=True
        else:raise AssertionError(name)
    baseline=SimpleNamespace(backend=SimpleNamespace(_current=replace(raw,choice_metadata=editable(raw.choice_metadata)),_backend=e._source._backend))
    assert session.verified_rows(baseline,p)==owner.rows
    check('stale source',lambda d:d.update(packet_sha256='expired'))
    check('return points to ordinary gold',lambda d:d['choices'][0].update(sim_action=82))
    check('wrong purse origin',lambda d:d['choices'][1]['source_ref'].update(public_slot=0))
    check('wrong amount',lambda d:d['choices'][0].update(parameters=(999,0,0,0)))
    check('wrong card identity',lambda d:next(c for c in d['choices'] if c['kind_name']=='CARD')['card_identity'].update(native_id='wrong'))
    check('card choice relabelled as Bowl',lambda d:next(c for c in d['choices'] if c['kind_name']=='CARD').update(kind_name='SINGING_BOWL'))
    check('hidden exit',lambda d:next(c for c in d['choices'] if c['kind_name']=='SKIP').update(legal=False))
    check('wrong Bowl origin',lambda d:d['choices'][-1]['source_ref'].update(container='combat_hand_cards'))
    try:session.Purses(owner.provider,owner.core,case['purse']+1)
    except session.Unsupported:out['wrong prior stolen value']=True
    else:raise AssertionError('Unwitnessed theft accepted')
    return out
if __name__=='__main__':
    capture.campaign.write(capture.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,
         cases={str(i):run(i) for i in (1096,2499,3588)}))
