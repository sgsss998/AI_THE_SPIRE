"""Replay all original-game fork evidence against this edition, leaving each source bundle immutable."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired as cards
from ..following_combat.capture import replay,step,legal
from ..joint_reward_stops import chest_original,chest_rule
from ..forge_with_ornithopter import verify as forge
from ..mushroom_statue_loot import paired as mushrooms
from . import campaign,edition

def chest():
    home=chest_original.HERE;files=campaign.files
    before=files.read(home/'CHEST_CHECK.json')
    case=files.read(home/'CASE_493.json')
    report=[]
    for branch in before['original_branches']:
        path=home/('CHEST_'+branch['branch']+'.json');real=files.read(path)
        assert files.sha(path)==branch['original_sha256'] and real['source']==RETAIL and not real['errors']
        e,s,f=replay(edition,case['job'],case['actions'])
        rows=[]
        for i,frame in enumerate(real['rows']):
            observation=cards.retail(frame);model=cards.model(e,f)
            cards.compare(model,observation)
            assert observation==branch['frames'][i]['original']
            cmd=frame.get('cmd');a=None
            if cmd:
                a=171 if cmd=='proceed' else model['controls'][int(cmd.split()[1])]
                assert a==branch['frames'][i]['public_action'] and a in legal(f)
                old=f;f=step(s,f,a)
                assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
            rows.append(dict(command=cmd,public_id=a,fields=list(observation)))
        assert f.state.vector[6]==5
        report.append(dict(branch=branch['branch'],original_sha256=files.sha(path),rows=rows))
    e,s,f=replay(edition,case['job'],case['actions'][:-1])
    physical=lambda f,v:replace(f,state=replace(f.state,vector=tuple(v)))
    old=physical(f,e._raw.raw_base)
    new=step(s,f,case['actions'][-1])
    observed=physical(new,e._raw.raw_base)
    assert chest_rule.last_charge(old,observed)
    counter=next(i+1 for i in range(32,112,2) if old.state.vector[i]==chest_rule.chests.DOLL)
    for slot in (0,2,3,6,14,23,counter):
        v=list(observed.state.vector);v[slot]+=1
        assert not chest_rule.last_charge(old,physical(observed,v))
    return dict(branches=report,states=sum(len(r['rows']) for r in report),commands=sum(len(r['rows'])-1 for r in report),wrong_openings_rejected=7)

def run(label):
    files=campaign.files
    if label=='493':
        result=chest()
    elif label=='4939':
        captured=files.read(forge.source.HERE/'PAIRS.json')
        branches=[bind(forge.pair,edition=edition)(name) for name in forge.TESTS]
        # The local snapshot contains tuples; persisted comparison data is JSON.
        import json
        assert json.loads(json.dumps(branches))==captured['cases']
        result=dict(branches=branches,states=sum(len(r['frames']) for r in branches),
                    commands=sum(len(r['frames'])-1 for r in branches))
    elif label=='804':
        captured=files.read(mushrooms.source.HERE/'PAIRED.json')
        branches=[bind(mushrooms.run,edition=edition)(name) for name in mushrooms.original.PLANS]
        assert branches==captured['branches']
        result=dict(branches=branches,states=captured['states'],commands=captured['confirmed_inputs'],original_rejections=captured['refusals'])
    else:raise ValueError(label)
    result.update(signature=edition.interface_signature().state_sha256,source=RETAIL)
    files.write(campaign.HERE/f'ORIGINAL_{label}.json',result)
    print(label,result['states'],result['commands'],flush=True)
if __name__=='__main__':
    import sys
    for group in sys.argv[1:] or ('493','4939','804'):run(group)
