from dataclasses import replace
from . import source,candidate,history
from ..following_combat.capture import replay
def run():
    i=4704;p,c=source.record(i);_,_,f=replay(candidate,c['source_job'],c['inputs'])
    assert isinstance(f,history.Recorded) and not candidate.checks.audit_frame(f)
    v=f.state.vector;live=next((key,slot) for key,(slot,row) in history.coordinates(v).items() if row[6])
    key,slot=live;old=f.retired_receipts
    fake=((key,slot,old[0][2],old[0][3]),*old[1:]);replaced=replace(f,retired_receipts=fake)
    val=list(v);val[0]+=1;wrong_hp=replace(f,state=replace(f.state,vector=tuple(val)))
    extras=list(f.supported_actions);extras[170]=not extras[170];wrong_menu=replace(f,supported_actions=tuple(extras))
    cases={'live_target':replaced,'altered_hp':wrong_hp,'altered_menu':wrong_menu}
    result={k:candidate.checks.audit_frame(obj) for k,obj in cases.items()}
    assert all(result.values()) and result['live_target'][0]['kind']=='retired slime body'
    source.roster.d.write(source.HERE/'BAD_RECEIPTS.json',dict(version=candidate.interface_signature().state_sha256,index=i,input=source.roster.d.sha(p),rejected=result))
    print(result,flush=True)
if __name__=='__main__':run()
