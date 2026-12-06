from ..registered_turn_casualties import diagnose as prior
from ..following_combat.capture import replay,step
from . import original,candidate
def run():
    file=original.HERE/'ORIGINAL_8112_corrected.json';db=original.parent.direct.survey.d;n=db.read(file)
    c,p=prior.direct.inputs(8112);e,s,f=replay(candidate,c['job'],p[:-1]);lookup={};rows=[]
    for j,r in enumerate(n['rows']):
        if j:
            prev=f;f=step(s,f,170);assert not candidate.checks.audit_transition(prev,170,f)
        w=r['witness'];powers=dict(w['powers']);powers['Wraith Form v2']=-powers['Wraith Form v2']
        d,menu=prior.compare(e,f,dict(r,witness=dict(w,powers=powers)),lookup,j==0);rows.append(dict(step=f.engine_steps,differences=d,menu=menu))
    db.write(original.HERE/'PAIRED.json',dict(signature=candidate.interface_signature().state_sha256,rows=rows,original=db.sha(file),uuid=lookup))
    print([(r['step'],list(r['differences'])) for r in rows])
if __name__=='__main__':run()
