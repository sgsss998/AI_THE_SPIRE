"""Compare both complete interfaces to the same original encounter and prove exclusions on real and adapted controls."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import gzip,json
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .. import arena,cultist_blast
from ....deep_state.natural import run as natural
from . import candidate

HERE=Path(__file__).resolve().parent
STEPS={455:(0,),462:(2,),595:(0,2),622:(1,),717:(0,1)}

def original(tag):
    src=arena.HERE/f'original-inputs-991784430-{tag}.jsonl.raw.gz'
    with gzip.open(src,'rt') as stream:
        return {r['step']:r['source']['game_state'] for r in map(json.loads,stream) if r['step'] in {*STEPS,249}}

def run():
    editions=(cultist_blast,candidate.wrap(cultist_blast));sessions=[ed.make_session() for ed in editions]
    route=json.loads((arena.HERE/'ACT4_FURTHEST.json').read_bytes());seed=route['seed'];actions=route['actions']
    prior,cur=[s.reset(seed,ascension=20,final_act=True) for s in sessions];changed=[];exclusions={};expected=original('heart-full');repeat=original('original-complete')
    for step in range(len(actions)+1):
        old=prior.state.vector;new=cur.state.vector
        assert len(old)==len(new)==3652 and prior.supported_actions==cur.supported_actions and len(cur.supported_actions)==224
        delta=set(i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b);accepted=set()
        if step in STEPS:
            c=expected[step]['combat_state'];other=repeat[step]['combat_state'];roster=[]
            for slot in STEPS[step]:
                i=candidate.BASES[slot];actor=c['monsters'][slot];same=other['monsters'][slot]
                assert actor['id']==same['id'] and actor['is_gone'] and not actor['half_dead'] and actor['current_hp']==0 and actor['powers']==same['powers']==[]
                assert not any(new[i+10:i+52]) and any(old[i+10:i+52])
                accepted.update(j for j in range(i+10,i+52) if old[j]);roster.append(dict(slot=slot,actor=actor['id'],previous_values={j:old[j] for j in range(i+10,i+52) if old[j]},same_in_both_originals=True))
            changed.append(dict(step=step,floor=int(new[3]),actors=roster))
        assert delta==accepted,(step,delta,accepted)
        if step==249:
            signed=expected[step]['combat_state']['monsters'][1];assert signed['id']=='Mugger' and signed['current_hp']==50 and signed['is_gone'] and signed['powers'][0]['id']=='Thievery'
            assert old==new and new[1045+candidate.physics.STATUS['THIEVERY']]==20;exclusions['living_escaped_Mugger_preserves_20_thievery']=True
        if step==455:
            w=candidate.physics.r3.ordinary.observer().inspect(sessions[0].engine._source._env)
            assert candidate.clearable(last_before,170,prior,lambda:w)==(993,)
            for key in ('has_specimen','has_horn','end_queued','turn_ended','queue','card_queue'):
                ww=deepcopy(w);ww[key]=True;assert not candidate.clearable(last_before,170,prior,lambda:ww);exclusions[key]=True
            for key in ('half_dead','escaping','targetable','will_escape'):
                ww=deepcopy(w);ww['rows'][0][key]=True;assert not candidate.clearable(last_before,170,prior,lambda:ww);exclusions[key]=True
            assert not candidate.clearable(last_before,10,prior,lambda:w);exclusions['same_turn_direct_kill']=True
            for name in ('DARKLING','AWAKENED_ONE','FUNGI_BEAST'):
                ww=deepcopy(w);ww['rows'][0]['id']=name;data=list(old);data[993]=candidate.physics.MONSTERS[name]+1
                old_data=list(last_before.state.vector);old_data[993]=data[993];test_pre=replace(last_before,state=replace(last_before.state,vector=tuple(old_data)))
                test_post=replace(prior,state=replace(prior.state,vector=tuple(data)));assert not candidate.clearable(test_pre,170,test_post,lambda:ww);exclusions[name]=True
        if step<len(actions):
            last_before=prior;a=actions[step];assert cur.supported_actions[a]
            prior=natural.step(sessions[0],prior,a);cur=natural.step(sessions[1],cur,a)
    assert cur.done and cur.state.vector[:5]==(31,66,74,56,4)
    evidence={}
    for filename,actor in [('shield-clock-retail.json.gz','SpireShield'),('shield-right-pass-retail.json.gz','SpireSpear')]:
        f=arena.HERE.parent/'act_four_edits'/filename;entries=json.load(gzip.open(f,'rt'))['rows'];samples=[]
        for r in entries:
            for m in r['snapshot']['game_state'].get('combat_state',{}).get('monsters',[]):
                if m['id']==actor and m['is_gone']:samples.append([r['index'],[x['id'] for x in m['powers']]])
        assert any(p for i,p in samples) and any(not p for i,p in samples)
        evidence[filename]=dict(raw_sha256=sha256(f.read_bytes()).hexdigest(),states=samples)
    r7=arena.HERE.parents[1]
    fungi=json.loads((r7/'fungi/RESULT.json').read_bytes())['original_cases'][0]
    immediate=fungi['immediate_native']['enemies'][0];settled=fungi['settled_native']['enemies'][0]
    assert immediate==[0,24,0,2] and settled==[0,24,0,0];evidence['fungus_immediate_then_settled']=dict(immediate=immediate,settled=settled)
    dark=json.loads((r7/'deep_state/regrow/RETAIL.json').read_bytes())
    assert dark['jar_sha256']==RETAIL and dark['original_revive_heals']==[[52,26],[55,27],[56,28]]
    evidence['normal_Darkling_revive']=dark['original_revive_heals']
    methods=dump(('monsters.AbstractMonster','monsters.beyond.Darkling','monsters.beyond.AwakenedOne','monsters.exordium.FungiBeast'))
    death=methods['monsters.AbstractMonster']['updateDeathAnimation()V'];assert any('isDead:Z' in l for l in death) and any('ArrayList.clear' in l for l in death)
    proof=dict(original_game=RETAIL,method_sha256=sha256('\n'.join(death).encode()).hexdigest(),controlled_original_animation_exceptions=evidence,
               parent=editions[0].interface_signature().state_sha256,child=editions[1].interface_signature().state_sha256,originals=['heart-full','original-complete'],
               physical_witnesses='PHYSICAL.json',ordinary_actions=837,all_compared_states=838,checked_actions_each=224,observed_changed=changed,negative_branch_guards=exclusions,
               original_win=True,health=31,max_health=66,gold=74)
    (HERE/'RESULT.json').write_text(json.dumps(proof,indent=2)+'\n');print(proof['child'],len(changed),sum(len(r['actors']) for r in changed),flush=True)

if __name__=='__main__':run()
