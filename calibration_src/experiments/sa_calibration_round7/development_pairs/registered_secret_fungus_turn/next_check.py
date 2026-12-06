"""Record the first remaining mismatch after the natural policy plays Neutralize on the survivor."""
import gzip,json
from ..registered_secret_fungus import verify
from .check import HERE,d,replay,snapshot
from . import candidate

def run():
    p=HERE/'ORIGINAL_118.json.gz';doc=json.loads(gzip.decompress(p.read_bytes()))
    model_route=json.loads(gzip.decompress((HERE/'REGISTERED_9111.json.gz').read_bytes()))
    case=d.read(verify.HERE/'CASE_9111.json')
    assert doc['status']=='settled' and doc['source']==verify.RETAIL and doc['position']==d.sha(verify.HERE/'CASE_9111.json')
    assert model_route['actions']==case['actions']+[170,20]
    engine,_,f=replay(candidate,case['job'],model_route['actions'])
    source,final=doc['rows'][-2:]
    assert source['command']=='play 1 1' and source['witness']['hand'][0][1]=='Neutralize'
    b=snapshot(engine,f);physical=b['rows']['rows'][0]['powers']
    assert physical=={'CHOKED':3,'SPORE_CLOUD':2} and final['witness']['enemies'][0]['powers']=={}
    links={}; b['rows']['rows'][0]['powers']={}
    live=b['rows']['rows'][1]['powers']
    assert live.get('WEAK')==final['witness']['enemies'][1]['powers'].get('Weakened')==1
    live['WEAKENED']=live.pop('WEAK')
    verify.compare(final,b,links)
    actions=verify.rights(final)
    assert f.action_gaps==('death_boundary_unknown',) and not any(f.supported_actions)
    d.write(HERE/'NEXT_GAP.json',dict(original=d.sha(p),public_action=20,step=118,native_next=actions,model_next=[],
                                      corpse_powers_still_present_in_kernel=physical,
                                      survivors=final['witness']['enemies'],hp=final['hp'],energy=final['player']['energy'],
                                      other_measured_fields_agree=True,physical_ids=len(links)))
    print('Original accepted Neutralize, next options',actions,'survivor',final['witness']['enemies'][1])
if __name__=='__main__':run()
