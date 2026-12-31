from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from experiments.sa_calibration_round3.fresh.replay import model
from ..gremlin_leader.verify import at,step
from ..natural.run import HERE as NAT,follow,read,replay,write
from ..natural.public_deep import choose_rooms
from . import companion_build as ed
from .more import HERE


def run():
    checked=dump(('monsters.exordium.Cultist','monsters.city.Centurion','monsters.city.Healer','monsters.city.Chosen','monsters.exordium.Sentry','monsters.city.SphericGuardian'))
    for key in ('monsters.exordium.Cultist','monsters.city.Centurion'):
        code=checked[key]['die()V']
        assert any('AbstractMonster.die()V' in x for x in code)
        assert not any('addTo' in x or 'damage(' in x or 'applyPower' in x for x in code)
    assert any('AbstractMonster.isDying' in x for x in checked['monsters.city.Healer']['getMove(I)V'])
    assert 'die()V' not in checked['monsters.exordium.Sentry']
    assert any('addToBottom' in x for x in checked['monsters.city.SphericGuardian']['die()V'])
    rows=[]
    for name in ('detours-2185838190025345468/best-f21','detours-9078348180724918909/best-f25','opening_portfolio/run-7311000000000000003'):
        q=read(NAT/(name+'.json'));seed=q['seed'];line=q['actions']
        _,_,old=at(ed.base,seed,line)
        e,s,f=at(ed,seed,line);before=model(f,e);legal=before['supported']
        assert not any(old.supported_actions) and legal
        assert not any(10<=a<20 or 75<=a<80 for a in legal)
        target=None
        for a in (z for z in legal if 20<=z<30):
            e,s,f=at(ed,seed,line);after=model(step(s,f,a),e)
            if sum(after['enemies'][1][1::2])<sum(before['enemies'][1][1::2]):
                assert before['enemies'][0][1]==after['enemies'][0][1]==0
                target=dict(action=a,before=before['enemies'],after=after['enemies']);break
        # The exact start frame can offer only skill cards. Seek the next actual input
        # while checking each step still contains no action targeting the physical corpse.
        if not target:
            e,s,f=at(ed,seed,line)
            for i in range(11):
                choices=[a for a,b in enumerate(f.supported_actions) if b]
                assert not any(10<=a<20 or 75<=a<80 for a in choices)
                old_enemies=model(f,e)['enemies'];a=next((a for a in choices if 20<=a<30),170)
                if a not in choices:break
                f=step(s,f,a);new_enemies=model(f,e)['enemies']
                if len(new_enemies)==2 and sum(old_enemies[1][1::2])>sum(new_enemies[1][1::2]) and 20<=a<30:
                    target=dict(action=a,before=old_enemies,after=new_enemies,subsequent_inputs=i+1);break
        assert target, (name,legal,before['enemies'])
        out=follow(seed,-92,0,edition=ed,flavor=62,explicit_actions=line,opening_record={},defensive=True,
                   boss_style=6,commit_choices=True,planned_rooms=choose_rooms('early_fights'))
        out['independent_replay']=replay(out);write(HERE/f'companions-{seed}.json',out)
        row=dict(seed=seed,source=name,source_actions=line,old_public=0,restored=legal,case=target,
                 peak=out['peak'],end=out['end'],reason=out['reason'],steps=len(out['actions']))
        rows.append(row);write(HERE/'COMPANIONS.json',dict(retail=RETAIL,cases=rows))
        print(seed,legal,target,out['peak'],out['reason'],out['end']['hp'],flush=True)
if __name__=='__main__':run()
