"""Reproduce all ten historical choice boundaries, select every available option, and replay their original policies."""
import json,os,traceback
from pathlib import Path
from tempfile import TemporaryDirectory
from ..discovery_after_casualty import branches,natural as source_routes
from ..discovery_boss_healing import checkpoint
from ..louse_eviscerate import source as louse
from ..library_egg_belt import source as books
from ..bowl_doll_followups import paired as rewards
from ..following_combat.capture import replay,step,legal
from ...selection_inventory.card_potions import session as card_observer
from . import campaign,edition

def cases():return campaign.files.read(branches.HERE/'CURRENT.json')['cases']

def checked_branch(e,s,f,case,a):
    idx=case['index']
    if idx in (1008,4939):
        proved=checkpoint.branch(e,s,f,a)
        reference=campaign.files.read(checkpoint.HERE/f'CHECKPOINT_{idx}.json')['branches']
        prior=next(b for b in reference if b['action']==a)
        assert proved['expected']==prior['expected'] and proved['added']==prior['added']
        assert proved['before']['hp']==prior['before']['hp'] and proved['after']['hp']==prior['after']['hp']
        return dict(action=a,observed_card=proved['expected'],added=proved['added'],before_hp=proved['before']['hp'],after_hp=proved['after']['hp'])
    before=card_observer.extension().cards(e._source._env)
    known={c[1] for group in before for c in group};v=f.state.vector
    expected=None if a==177 else e._raw.choice_metadata['choices'][a-110]['card_identity']['observation_id']
    after=step(s,f,a);post=card_observer.extension().cards(e._source._env)
    fresh=[c for group in post for c in group if c[1] not in known]
    assert not fresh if expected is None else len(fresh)==1 and fresh[0][0]==expected and fresh[0][4]==min(0,fresh[0][3])
    assert after.state.vector[:22]==v[:22] and legal(after)
    if idx==6830:
        original=campaign.files.read(louse.HERE/'CHECK.json');reference=next(r for r in original['branches'] if r['a']==a)
        assert json.loads(json.dumps(fresh))==reference['added'] and f.state.vector[1045+1]==0 and f.state.vector[1045+3]==0
    return dict(action=a,observed_card=expected,added=fresh,after=legal(after),gaps=after.action_gaps)

def offers():
    reports=[];total=0
    for case in cases():
        job=case['job'];e,s,f=replay(edition,job,case['prefix']);menu=legal(f)
        assert menu==[x[0] for x in case['physical_actions']] and f.policy_mask==f.supported_actions and not f.action_gaps,(case['index'],menu,f.action_gaps)
        rows=[]
        with TemporaryDirectory() as tmp:
            for a in menu:
                target=Path(tmp)/str(a);pid=os.fork()
                if pid==0:
                    try:
                        target.write_text(json.dumps(checked_branch(e,s,f,case,a)));os._exit(0)
                    except BaseException:
                        target.write_text(traceback.format_exc());os._exit(1)
                _,status=os.waitpid(pid,0)
                if status:raise RuntimeError(target.read_text())
                rows.append(json.loads(target.read_text()))
        total+=len(rows);reports.append(dict(index=case['index'],prefix=len(case['prefix']),seed=job['seed'],menu=menu,branches=rows))
        print(case['index'],menu,flush=True)
    assert len(reports)==10 and total==39
    campaign.files.write(campaign.HERE/'OFFERS10.json',dict(signature=edition.interface_signature().state_sha256,cases=reports,verified_branches=total))

def natural():
    results=[]
    for case in [*cases(),*[dict(index=i,**{k:v for k,v in books.old_source.retained(i).items() if k in ('actions','job')}) for i in (5965,7039)]]:
        idx=case['index'];prefix=case.get('prefix',case.get('actions'));job=case['job']
        _,data=campaign.run_job(job,edition.__name__,2000);r=json.loads(data)
        assert r['actions'][:len(prefix)]==prefix and len(r['actions'])>len(prefix),(idx,len(prefix),len(r['actions']))
        assert r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
        if idx==7039:
            lib=campaign.files.read(books.HERE/'NATURAL.json')
            assert r['actions'][:len(lib['inputs'])]==lib['inputs']
        row=dict(index=idx,seed=job['seed'],prefix=len(prefix),inputs=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],
            cause=r['cause'],partial=r['incomplete_action_sets'],semantic=r['semantic_counts'],repeat=r['determinism'],process=r['audited_process_sha256'],trace=r['trace_sha256'])
        results.append(row);print(idx,row['inputs'],row['floor'],row['reason'],flush=True)
    campaign.files.write(campaign.HERE/'NATURAL12.json',dict(signature=edition.interface_signature().state_sha256,records=results))

def reward_orders():
    rows=[rewards.run(label,edition) for label in rewards.original.PLANS]
    campaign.files.write(campaign.HERE/'REWARDS.json',dict(signature=edition.interface_signature().state_sha256,branches=len(rows),frames=sum(len(r['frames']) for r in rows),
        records=[dict(branch=r['branch'],original=r['original'],states=len(r['frames'])) for r in rows]))
    from ..library_egg_belt import paired
    from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
    from types import SimpleNamespace
    records=[]
    def save(path,data):records.append(data)
    proxy=SimpleNamespace(**{**vars(books),'campaign':SimpleNamespace(read=campaign.files.read,sha=campaign.files.sha,write=save)})
    for i in (*range(20),-1):bind(paired.run,edition=edition,source=proxy)(i)
    assert len(records)==21 and all(r['signature']==edition.interface_signature().state_sha256 for r in records)
    campaign.files.write(campaign.HERE/'BOOKS.json',dict(signature=edition.interface_signature().state_sha256,branches=21,frames=sum(len(r['branch']) for r in records),
        states=[dict(slot=r['slot'],original=r['original'],card=r['picked'],rejected=r['native_rejected']) for r in records]))

if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:{'offers':offers,'natural':natural,'rewards':reward_orders}[name]()
