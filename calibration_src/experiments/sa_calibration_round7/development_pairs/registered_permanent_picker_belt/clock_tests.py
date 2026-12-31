"""Replay actual prior plays and check original UUID/physical occurrence and the exact paid cost after Liquid."""
from . import source,complete
from ..registered_hand_bottle_rules.bark import souls
from ...liquid_memories.single.session import objects
import sys,traceback

def check(p):
    d=source.files.read(p);i,pick,wait,*extra=d['spec'];c=source.files.read(source.HERE/f'CASE_{i}.json');e,s,f=source.old.hand.replay(complete,c['job'],c['prefix']);x=next(r for r in d['rows'] if r['command'].startswith(('delay','grid ')));w=x['witness'];raw=objects(e._source._env)[1];uid_to_id={z[0]:card[1] for z,card in zip(w['discard'],raw)}
    want=tuple(uid_to_id[z['uuid']] for z in x['souls']['bodies'] if z['group']=='DISCARD_PILE');got=souls.decode(f.state.vector);legal=source.old.hand.legal(f)
    if extra:
        slot=next(j for j,v in enumerate(c['inventory']) if v);a=(70 if extra[0]=='use' else 105)+slot;f=source.old.hand.step(s,f,a);got=souls.decode(f.state.vector)
    ids=() if got is None else got[0];assert ids==want,(i,'live flights',ids,want,legal,extra)
    if wait:
        for _ in range(1 if wait=='next' else len(ids)):
            assert f.supported_actions[223]
            before=f;f=source.old.hand.step(s,f,223);assert not complete.checks.audit_transition(before,223,f)
    latest=next(r for r in d['rows'] if r['command'].startswith('grid '));expected_remaining=[uid_to_id[z['uuid']] for z in latest['souls']['bodies'] if z['group']=='DISCARD_PILE'];decoded=souls.decode(f.state.vector);assert list(decoded[0] if decoded else ())==expected_remaining,(i,wait,'remaining',decoded,expected_remaining)
    old=f;f=source.old.hand.step(s,f,110+pick);assert not complete.checks.audit_transition(old,110+pick,f)
    target=raw[pick][1];actual,= [r for r in objects(e._source._env)[0] if r[1]==target];native_uuid=w['discard'][pick][0]
    after=next(r for r in d['rows'][d['rows'].index(x)+1:] if any(z[0]==native_uuid for z in r['witness']['hand']))
    expected,=[z for z in after['witness']['hand'] if z[0]==native_uuid];assert actual[4]==expected[3],(i,target,actual,expected)
    proof=dict(signature=complete.interface_signature().state_sha256,original=source.files.sha(p),source=p.name,spec=d['spec'],flights=ids,native_uuid=native_uuid,instance=target,original_cost=expected[3],model_cost=actual[4]);folder=source.HERE/'replays'/proof['signature'];folder.mkdir(parents=True,exist_ok=True);source.files.write(folder/p.name.replace('CAUSAL','CLOCK'),proof);print(p.name,'OK',flush=True)
if __name__=='__main__':
    errors=[]
    for p in sorted(source.HERE.glob(sys.argv[1] if sys.argv[1:] else 'CAUSAL_[0-9]*.json')):
        try:check(p)
        except Exception:
            txt=traceback.format_exc();print(p.name,txt.splitlines()[-1][:210],flush=True);errors.append(dict(file=p.name,message=txt))
    if errors:raise SystemExit(1)
