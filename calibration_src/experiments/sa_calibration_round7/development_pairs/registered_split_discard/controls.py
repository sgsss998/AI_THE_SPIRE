"""Keep a fresh death, a seven-body roster, and an unrelated discard outside this repair."""
from dataclasses import replace
from ..registered_looter_terminal.audit import read_packed
from ..following_combat.capture import replay
from . import source,candidate,session

def run():
    sig=source.roster.edition.interface_signature().state_sha256;out=[]
    for i in (1047,1998,4704,8696):
        p=source.roster.HERE/'states'/sig/f'{i:04}.json.gz';c=read_packed(p)
        a=c['after'];e,_,new=replay(candidate,c['source_job'],c['inputs'])
        assert new.engine_steps==a['steps'] and list(new.action_gaps)==a['gaps'] and new.page==a['page']
        assert [k for k,v in enumerate(new.supported_actions) if v]==a['full_actions']
        fresh=source.roster.snapshot(e,new)
        for key in ('raw_rows','rows','piles','exhaust','cash_hp','hidden'):
            import json
            assert json.loads(json.dumps(fresh[key]))==a[key]
        out.append(dict(index=i,source=source.roster.d.sha(p),old=c['summary']['old'],gaps=a['gaps'],new_deaths=c['summary']['new'],
                        physical_order=a['rows']['physical_order'],selection=a['selection']['task_name']))
    # A malformed ghost record is also ineligible when the actual actor type, max HP or lineage differs.
    from ..registered_child_split_lifecycle.lineage import core
    row=(1,0,67,0,1,0,0,3,18,1,*([0]*42));boss=(46,0,150,0,1,0,0,17,0,0,*([0]*42))
    old=core.Split(0,16,14,boss,row)
    assert session.same_lineage(old,replace(old,parent=(*row[:7],17,0,0,*row[10:])))
    rejected=[replace(old,side=1),replace(old,size=13),replace(old,floor=15),replace(old,parent=(*row[:2],68,*row[3:])),
              replace(old,parent=(*row[:6],1,*row[7:])),replace(old,boss=(*boss[:2],149,*boss[3:]))]
    assert not any(session.same_lineage(old,x) for x in rejected)
    source.roster.d.write(source.HERE/'CONTROLS.json',dict(signature=candidate.interface_signature().state_sha256,
        archived=out,altered_lineages_rejected=len(rejected)))
    print(len(out),len(rejected),flush=True)
if __name__=='__main__':run()
