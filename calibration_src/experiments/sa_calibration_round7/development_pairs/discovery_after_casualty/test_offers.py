from dataclasses import replace
from . import session
from .branches import HERE,campaign,at

def run():
    case=next(r for r in campaign.read(HERE/'CURRENT.json')['cases'] if r['index']==603)
    e,s,f=at(case);raw=e._raw;env=e._source._env
    assert set(session.offer_actions(raw,f,env))=={110,111,112,177}
    def with_rows(edit):
        choices=[dict(r) for r in raw.choice_metadata['choices']]
        edit(choices)
        return replace(raw,choice_metadata=dict(raw.choice_metadata,choices=choices))
    tests={
        'wrong original card':with_rows(lambda rows:rows[0].update(card_identity=rows[1]['card_identity'])),
        'stale slot':with_rows(lambda rows:rows[1].update(slot=0)),
        'wrong card parameters':with_rows(lambda rows:rows[1].update(parameters=(0,0,0,0))),
        'swapped target':with_rows(lambda rows:rows[2].update(sim_action=81)),
        'skip not authorized':with_rows(lambda rows:rows[-1].update(legal=False)),
        'hidden extra command':replace(raw,bindings=raw.bindings[:-1]),
        'wrong object receipt':replace(raw,packet_sha256='0'*64),
    }
    for name,changed in tests.items():assert session.offer_actions(changed,f,env) is None,name
    campaign.write(HERE/'NEGATIVE.json',dict(case=603,passed=list(tests)))
if __name__=='__main__':run()
