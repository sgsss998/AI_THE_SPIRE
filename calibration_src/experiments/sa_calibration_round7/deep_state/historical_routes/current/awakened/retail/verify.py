from copy import deepcopy
from tempfile import TemporaryDirectory
from .compare import HERE,run,step,prepared,build,digest,write
from . import rebirth,candidate,guarded_rules
from .. import candidate as former
from ..session import fight

def verify():
    guarded_rules.run()
    results={}
    for case,inputs in [('gate',5),('survivor',4)]:
        out=run(candidate,'RESULT.json',case)
        assert out['combat_inputs_taken']==inputs and out['reached_second_boss'] and not out['differing_field_groups'],(case,out['steps'][-1],out['differing_field_groups'])
        assert all(r['fields'].get('true_death_releases_cultists',[False,False])[0]==r['fields'].get('true_death_releases_cultists',[False,False])[1] for r in out['steps'])
        assert out['steps'][-1]['fields']['enemies'][0]==[['deca',265,265,0],['donu',265,265,0]]
        results[case]={k:out[k] for k in ('original_archive_sha256','original_inputs','combat_inputs_taken','checked_positions','field_group_comparisons','differing_field_groups','reached_second_boss')}
    old=run(former,'PREVIOUS.json','gate')
    assert old['combat_inputs_taken']==2 and old['steps'][-1]['gaps']==('death_boundary_unknown',)
    with TemporaryDirectory() as tmp:
        ext=build(tmp,HERE/'entry.cpp','_r7_awakened_controlled_entry')
        e,s,f=prepared(candidate,35,ext.prepare);f=step(s,f,110);f=step(s,f,20);f=step(s,f,30)
        w=fight.r3.ordinary.observer().inspect(e._source._env)
        assert rebirth.paused(f,w)=={1,2} and not rebirth.unawakened(f)
        for key,val in [('queue',1),('over',True),('physical_order',[2,0,1]),('alive',0),('has_specimen',True)]:
            wrong=deepcopy(w);wrong[key]=val;assert rebirth.paused(f,wrong) is None,key
        for idx,key,val in [(2,'id','DARKLING'),(2,'half_dead',False),(2,'hp',1),(2,'targetable',True),(0,'half_dead',True),(1,'escaping',True)]:
            wrong=deepcopy(w);wrong['rows'][idx][key]=val;assert rebirth.paused(f,wrong) is None,key
    assert results['survivor']['checked_positions']==5 and results['gate']['checked_positions']==6
    write(HERE/'VERIFIED.json',dict(source_sha256=digest(HERE/'rebirth.py'),entry=digest(HERE/'entry.cpp'),
         original_rules=digest(HERE/'ORIGINAL_RULES.json'),previous_stops_after=old['combat_inputs_taken'],invalid_witnesses_rejected=11,cases=results))
if __name__=='__main__':verify()
