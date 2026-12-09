"""Compare every paired decision to the actual native autosave variation."""
from . import edition,original,survey
from ..registered_wheel_removal.source import current
from ..act_two_registered_grids.paired import fork_test
from ..following_combat.capture import step,legal
from ...shop_range.followup import effects
from experiments.sa_calibration_round3.fresh.replay import model

ACTIONS={'gold':110,'take':110,'open':110,'drink':70,'discard':105,'back':177,
         'claim_first':110,'claim_last':113,'leave':171}
def branch(e,s,f,name):
    src=survey.HERE/f'ORIGINAL_{name}.json';evidence=survey.campaign.files.read(src)
    assert evidence['status']=='matched'
    checks=[]
    for r in evidence['rows']:
        x=current(e,f);m=model(f,e);kind=r['screen'];op=r.get('op')
        belt=[p[0] if p[0]!='Potion Slot' else None for p in r['belt']]
        assert list(x['stats'][:5])==r['stats'] and x['held']==r['relics'] and [c[:2] for c in x['master']]==[c[:2] for c in r['deck']],(name,op,x['stats'],r['stats'])
        assert x['belt']==belt,(name,op,x['belt'],belt)
        assert not f.action_gaps and f.policy_mask==f.supported_actions,(name,op,kind,f.page,f.action_gaps)
        if kind=='MAP':
            assert f.state.vector[6]==5 and m['next_x']==r['next_x'] and op is None
            break
        assert f.page==kind,(name,op,kind,f.page)
        either={i+70 for i,(_,use,drop) in enumerate(r['belt']) if use}|{105+i for i,(_,use,drop) in enumerate(r['belt']) if drop}
        if kind=='COMBAT_REWARD':
            native=[]
            for opt in r['rewards']:
                k=opt['reward_type']
                native.append([k,opt['gold'] if k=='GOLD' else 'entropicbrew' if k=='POTION' else None])
            assert m['rewards']==native,(op,m['rewards'],native)
            rights=either|set(range(110,110+len(native)))|{171}
        else:
            assert m['offered_cards']==[c[:2] for c in r['cards']]
            rights=either|set(range(110,110+len(r['cards'])))|{177}
        assert set(legal(f))==rights,(name,op,kind,legal(f),rights)
        a=ACTIONS[op];before=f
        random_before=effects.reader().streams(e._source._env)[0]
        f=step(s,before,a)
        assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(before,a,f)
        checks.append(dict(screen=kind,belt=belt,rights=sorted(rights),action=a,
                      potion_rng_calls_before=random_before[2],potion_rng_calls_after=effects.reader().streams(e._source._env)[0][2]))
    return dict(archive=survey.campaign.files.sha(src),decisions=checks,end_floor=f.state.vector[3])
def run():
    cfg=survey.campaign.files.read(survey.arena.HERE/'ACT4_FURTHEST.json');e=edition.make_engine();s=edition.make_session(e)
    f=s.reset(cfg['seed'],ascension=20,final_act=True)
    for a in cfg['actions'][:264]:f=step(s,f,a)
    results={name:fork_test(branch,e,s,f,name) for name in original.SCRIPTS}
    doc=dict(signature=edition.interface_signature().state_sha256,seed=cfg['seed'],prefix=264,branches=results)
    survey.campaign.files.write(survey.HERE/'PAIRED.json',doc);print(doc,flush=True)
if __name__=='__main__':run()
