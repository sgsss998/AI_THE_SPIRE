"""Prove every native physical hand target, replacement and undo against the signed public engine."""
from copy import deepcopy
import gzip,json
from silent_env.runtime import StaleFrameError
from ..following_combat.capture import step
from . import compare,original
HERE=original.HERE
files=original.native.previous.campaign.files
def read(p):return json.load(gzip.open(p))
def branch(name,report,journal):
    path=HERE/f'ORIGINAL_{name}.json.gz';trial=read(path)
    assert trial['status']=='settled' and trial['seed']==report['seed'] and trial['journal']==journal and trial['prefix']==10
    e=compare.joint.edition.make_engine();s=compare.joint.edition.make_session(e);f=s.reset(report['seed'])
    for row in report['rows'][:10]:
        if row['public_action'] is not None:f=step(s,f,row['public_action'])
    ids={}
    for stage,record in enumerate(trial['rows']):
        raw=record['raw'];snap=dict(raw=raw);source=raw['game_state']['screen_state']
        bindings=compare.menu(snap,f,e);public={i for i,b in enumerate(f.supported_actions) if b}
        assert bindings and set(bindings)==public and f.policy_mask==f.supported_actions and not f.action_gaps
        if stage==0:
            ids={t[1]['uuid']:t[1]['model_instance'] for t in bindings.values()}
            assert len(set(ids.values()))==len(ids)==4
        if stage and source['selected']:
            corrupt=deepcopy(snap);cards=corrupt['raw']['game_state']['screen_state']['selected'];cards[0]['uuid']=source['hand'][0]['uuid']
            assert compare.menu(corrupt,f,e) is None
        cmd=record['command'];aid,evidence=next((a,t[1]) for a,t in bindings.items() if t[0]==cmd)
        assert ids[evidence['uuid']]==evidence['model_instance']
        saved=f;f=step(s,f,aid)
        try:step(s,saved,aid)
        except StaleFrameError:pass
        else:raise AssertionError('Expired hand selection remained usable')
    assert cmd=='key CONFIRM' and selected(evidence,trial['rows'][-1]['raw'])
    g=trial['after']['game_state'];b=g['combat_state'];powers=[p for p in b['player']['powers'] if p['id']=='Night Terror']
    p,=powers;template=p['card'];assert template['uuid'] not in ids and len({z['uuid'] for z in b['hand']})==len(ids)
    assert template['id']==evidence['card'] and template['upgrades']==0 and p['amount']==3 and compare.pending(g,f,e)==3
    hands=compare.single.cards(e);assert [z[1] for z in hands[0]]==[ids[x['uuid']] for x in b['hand']]
    assert hands[0][-1][1]==evidence['model_instance'] and hands[-2][0][1]==evidence['model_instance'] and hands[-1]==(3,)
    bad=deepcopy(g);bad['combat_state']['player']['powers'][-1]['card']['upgrades']+=1
    assert compare.pending(bad,f,e) is None
    return dict(branch=name,original=files.sha(path),selected=evidence['uuid'],model_instance=evidence['model_instance'],slot=evidence['physical_slot'],
                card=template['id'],copy_template=template['uuid'],copies=3,steps=len(trial['rows']))
def selected(evidence,raw):
    card,=raw['game_state']['screen_state']['selected'];return (card['uuid'],card['id'])==(evidence['uuid'],evidence['card'])
def run():
    path=HERE/'originals/30.json.gz';r=read(path);journal=files.sha(original.native.archive(30)/'ACTIONS.jsonl')
    assert journal==r['journal_sha256'] and r['original_inputs']==r['checked_original_inputs']==119
    branches=[branch(name,r,journal) for name in original.BRANCHES]
    assert [b['slot'] for b in branches[:4]]==list(range(4)) and len({b['model_instance'] for b in branches[:4]})==4
    files.write(HERE/'VERIFIED.json',dict(seed=r['seed'],signature=compare.joint.edition.interface_signature().state_sha256,game=read(HERE/'ORIGINAL_undo.json.gz')['source'],
                source=journal,comparison=files.sha(path),branches=branches,remaining=r['unbound_or_different'],first=r['first_problem']))
    print('Verified all branches',[(b['branch'],b['slot']) for b in branches],flush=True)
if __name__=='__main__':run()
