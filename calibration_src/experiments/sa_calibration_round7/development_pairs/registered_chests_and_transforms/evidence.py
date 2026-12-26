"""Recheck original games 12 and 13 on the same edition as the 367 game campaign."""
import gzip
import json
from . import edition,originals
from ..registered_chaos_casts import audit as casts
from ..registered_random12_boundaries import audit as room
from ..registered_looter_terminal import audit as thief,model as enemy
from ..following_combat.capture import step,legal

HERE=originals.HERE
files=room.files

def twelfth():
    pair=room.packed(HERE/'originals/12.json.gz')
    proof=files.read(HERE/'chaos/AUDIT_12.json')
    assert proof['source']==files.sha(HERE/'originals/12.json.gz')
    assert proof['checked']==pair['checked_original_inputs']==pair['original_inputs']==428
    assert proof['signature']==pair['signature']['state_sha256']==edition.interface_signature().state_sha256
    previous=files.read(room.HERE/'AUDIT.json')
    for path,digest in previous['artifacts'].items():assert files.sha(room.HERE/path)==digest
    journal=[json.loads(x) for x in (room.SOURCE/'ACTIONS.jsonl').read_bytes().splitlines()]
    assert proof['journal']==pair['journal_sha256']==files.sha(room.SOURCE/'ACTIONS.jsonl')
    assert [(v['index'],v['phase'],room.bind_observation(v,journal)) for v in proof['remaining']]==[
            (r['index'],r['phase'],r['physical_cause']) for r in previous['animation_boundaries']]
    assert len(proof['verified'])==1 and len(proof['verified'][0]['casts'])==3 and all(proof['negative'][0]['refused'].values())
    assert pair['terminal_pairs']==[previous['terminal']]
    return dict(checked=428,compared_field_groups=pair['field_group_checks'],terminal=pair['terminal_pairs'],unexplained=0,
                original_journal=proof['journal'],replay=files.sha(HERE/'originals/12.json.gz'),
                native_witnesses=files.sha(room.HERE/'AUDIT.json'),new_card_instances=files.sha(HERE/'chaos/AUDIT_12.json'))


def thirteenth():
    pair=room.packed(HERE/'originals/13.json.gz')
    proof=files.read(thief.HERE/'AUDIT.json');result=[]
    assert pair['unbound_or_different']==[proof['raw_difference']] and pair['terminal_pairs']==proof['terminal']
    assert pair['signature']['state_sha256']==edition.interface_signature().state_sha256 and pair['checked_original_inputs']==pair['original_inputs']==132
    for delta in (0,1):
        w=enemy.reader();e=edition.make_engine();s=edition.make_session(e);f=s.reset(pair['seed'])
        for row in pair['rows'][:-1]:
            a=row['public_action']
            if a is not None:f=step(s,f,a)
        src=e._source._env;start=w.read(src)
        assert pair['rows'][-1]['public_action']==170 and f.state.vector[:3]==(1,66,81) and f.state.vector[900]==10
        if delta:w.one_extra_hp(src)
        after=step(s,f,170)
        def plain(v):return json.loads(json.dumps(v))
        model=plain(dict(delta=delta,before=start,after=w.read(src),before_row=f.state.vector[993:1004],
                        after_row=after.state.vector[993:1004],legal_before=legal(f),legal_after=legal(after),
                        done=after.done,coins_hp=[int(after.state.vector[2]),int(after.state.vector[0])]))
        archive=thief.read_packed(thief.HERE/f'RETAIL_plus{delta}.json.gz')
        assert archive['journal']==pair['journal_sha256']
        r=thief.compare(delta,model,archive);assert r==proof['branches'][delta]
        result.append(r)
    return dict(checked=132,compared_field_groups=pair['field_group_checks'],terminal=pair['terminal_pairs'],unexplained=0,
                original_journal=pair['journal_sha256'],replay=files.sha(HERE/'originals/13.json.gz'),
                native_witnesses=files.sha(thief.HERE/'AUDIT.json'),physical_twins=result)

if __name__=='__main__':
    data=dict(signature=edition.interface_signature().state_sha256,random12=twelfth(),random13=thirteenth(),
              purpose='development',samples=2)
    files.write(HERE/'ORIGINAL_PAIRS.json',data)
    print(data['signature'],[(name,data[name]['checked']) for name in ('random12','random13')],flush=True)
