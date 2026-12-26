"""Pair full original event branches, then exercise every displayed card with and without the held potion."""
import sys
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_library_effects import verify as previous
from ..act_two_registered_grids.paired import fork_test
from . import candidate,session,source

public_session=SimpleNamespace(PAGE=session.PAGE,current_deck=session.prior.current_deck)
inputs=SimpleNamespace(HERE=source.HERE,campaign=source.files,city=source.prior.city)
def before(i):
    assert i==3934
    c=source.files.read(source.HERE/'SOURCE_3934.json')
    e,s,f=source.prior.city.replay(candidate,c['job'],c['inputs'][:-1])
    assert e._raw.packet_sha256==c['before_packet']
    return e,s,f,c

check_one=bind(previous.check_one,source=inputs,before=before,edition=candidate,session=public_session)
each=bind(previous.each,source=inputs,edition=candidate,session=public_session)
def branches(name):
    outcome=check_one(3934,name)
    native=source.files.read(source.HERE/f'ORIGINAL_3934_{name}.json')
    old,new=(native['bottles'][name] for name in ('bottle_grid','bottle_after'))
    assert old['bound_index']==new['bound_index']==12 and old['flagged']==new['flagged']==[12]
    assert old['bound_uuid']==new['bound_uuid']==native['rows'][0]['deck'][12][2]
    assert old['bound_card']==new['bound_card']=='Neutralize' and new['deck_size']==old['deck_size']+1
    assert native['rows'][0]['stats']==[16,66,36,22]==native['rows'][-1]['stats']
    outcome.update(signature=candidate.interface_signature().state_sha256,bottles=native['bottles'])
    source.files.write(source.HERE/f'PAIRED_3934_{name}.json',outcome)
    print(name,len(native['rows']),outcome['selected'][:2],flush=True)

def physical():
    e,s,f,c=before(3934)
    f=source.prior.city.step(s,f,110)
    assert f.page==session.PAGE
    refs=session.bottles(e)
    def one(engine,api,page,case,index,drop):
        result=each(engine,api,page,case,index,drop)
        assert session.bottles(engine)==refs
        return result
    cases=[fork_test(one,e,s,f,c,index,drop) for drop in (False,True) for index in range(20)]
    source.files.write(source.HERE/'PHYSICAL_3934.json',dict(signature=candidate.interface_signature().state_sha256,
                      cases=cases,bottled=refs,choices=len(cases)))
    print('physical',len(cases),flush=True)
if __name__=='__main__':
    for item in sys.argv[1:]:
        if item=='physical':physical()
        else:branches(item)
