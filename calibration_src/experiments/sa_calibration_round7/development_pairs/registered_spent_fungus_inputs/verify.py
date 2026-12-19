"""Check the four actual actions, native object identities, post-action state and next menu."""
from pathlib import Path
import gzip,json
from ..registered_secret_fungus_turn import next_check,check
from ..registered_secret_fungus import verify as compare
from . import candidate,original
HERE=original.HERE
def run():
    d=check.d;case=d.read(compare.HERE/'CASE_9111.json');out=[]
    for a in original.BRANCHES:
        p=HERE/f'RETAIL_{a}.json.gz';doc=json.load(gzip.open(p))
        assert doc['source']==compare.RETAIL and doc['position']==d.sha(compare.HERE/'CASE_9111.json') and doc['status']=='settled'
        e,s,f=check.replay(candidate,case['job'],case['actions'][:-2]);links={};proof=[]
        for i,r in enumerate(doc['rows']):
            obs=check.snapshot(e,f)
            for j,actor in enumerate(obs['rows']['rows']):
                if i>=3 and not actor['targetable']:
                    assert actor['powers']=={'SPORE_CLOUD':2,'CHOKED':3} and not r['witness']['enemies'][j]['powers'] and not any(f.state.vector[1003:1045])
                    actor['powers']={}
                if 'WEAK' in actor['powers']:actor['powers']['WEAKENED']=actor['powers'].pop('WEAK')
            compare.compare(r,obs,links);ops=compare.rights(r)
            assert ops==[j for j,on in enumerate(f.supported_actions) if on] and f.policy_mask==f.supported_actions and not f.action_gaps
            assert not candidate.checks.audit_frame(f)
            proof.append(dict(step=f.engine_steps,action=r['command'],mask=ops,hp=r['hp'],enemy_hp=[z['hp'] for z in r['witness']['enemies']]))
            if i<5:
                n=compare.step(s,f,(0,111,170,20,a)[i]);assert not candidate.checks.audit_transition(f,(0,111,170,20,a)[i],n);f=n
        assert len(proof)==6;out.append(dict(action=a,file=d.sha(p),link_count=len(links),boundaries=proof))
    d.write(HERE/'VERIFIED.json',dict(signature=candidate.interface_signature().state_sha256,jar=compare.RETAIL,case=d.sha(compare.HERE/'CASE_9111.json'),branches=out))
    print('verified',len(out))
if __name__=='__main__':run()
