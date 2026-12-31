"""Audit the 29 previously flagged death boundaries against the current signed interface before changing any rule."""
from pathlib import Path
from ... import campaign,returned_original_gifts as current
from ..death_causes import cohort
from ..following_combat.capture import step
from ...death_family import session as battle
from ...wall.verify import legal
HERE=Path(__file__).resolve().parent
def inputs():
    return campaign.read(cohort.HERE/'GROUPS.json')['groups']['angry_gremlin']
def audit(case):
    idx=case['index'];old=campaign.read(cohort.HERE/'cases'/f'{idx}.json');job=old['job']
    rng=job['process_rng'];e=current.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    s=current.make_session(e);f=s.reset(job['seed'])
    for n,a in enumerate(old['prefix']):
        if not f.supported_actions[a]:
            return dict(i=idx,seed=job['seed'],status='changed_prefix',first=n,action=a,gaps=f.action_gaps)
        f=step(s,f,a)
    snap=cohort.survey.state(e,f)
    live=snap['rows']['rows']
    fields=('id','hp','max','targetable','powers')
    prev=old['last_after']['rows']['rows']
    same=[tuple(a[k] for k in fields) for a in live]==[tuple(a[k] for k in fields) for a in prev]
    return dict(i=idx,seed=job['seed'],prefix=len(old['prefix']),status='still_blocked' if same and 'death_boundary_unknown' in f.action_gaps else 'covered' if same and f.policy_mask is not None else 'different',gaps=f.action_gaps,same_actors=same,
                actor_rows=live,action=old['last_action'],played=old['played'],floor=old['floor'],legal=legal(f),
                last_before=old['last_before'],last_after=old['last_after'],history=old['physical_history'])
def run():
    cases=inputs();records=[];(HERE/'cases').mkdir(exist_ok=True)
    for case in cases:
        r=audit(case);records.append(r);campaign.write(HERE/'cases'/f"{r['i']}.json",r)
        print(r['i'],r['status'],flush=True)
    from collections import Counter
    campaign.write(HERE/'BASELINE.json',dict(parent=current.__name__,signature=current.interface_signature().state_sha256,source=campaign.sha(cohort.HERE/'GROUPS.json'),status=Counter(r['status'] for r in records),cases=[{k:r.get(k) for k in ('i','seed','status','gaps','played','action','floor','prefix')} for r in records]))
if __name__=='__main__':run()
