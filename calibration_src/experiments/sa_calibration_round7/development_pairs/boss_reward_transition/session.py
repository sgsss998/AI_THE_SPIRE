"""Match an Act I/II boss reward exit to the next numbered room and its entry relics."""
from experiments.reward_ui_adapter.adapter import require
from ...boss_victory.session import BossReward
from ...event_results.session import relic_id,relics
from ...relic_switches.session import reader as relic_switches

BANK,ECTO,BLOODY,BLOOM=(relic_id(n) for n in ('MAW_BANK','ECTOPLASM','BLOODY_IDOL','MARK_OF_THE_BLOOM'))

def expected(before,after,flags,ending_flags):
    if len(before)!=len(after) or len(before)!=1761 or len(flags)!=9 or tuple(flags)!=tuple(ending_flags):
        return False
    if before[4] not in (1,2) or before[6:10]!=(2,0,7,0) or after[6:10]!=(3,0,8,0):return False
    held=dict(relics(before))
    if flags[1]!=(BANK in held) or flags[8] or (flags[5] and BANK not in held):return False
    coins=12 if flags[5] and ECTO not in held else 0
    hp=before[0]+(min(5,before[1]-before[0]) if coins and BLOODY in held and BLOOM not in held else 0)
    if after[:6]!=(hp,before[1],before[2]+coins,before[3]+1,*before[4:6]):return False
    if after[10:26]!=before[10:26] or after[29:322]!=before[29:322] or after[706:]!=before[706:]:return False
    slots=[after[i:i+6] for i in range(322,706,6) if any(after[i:i+6])]
    return (len(slots)==4 and len({r[1] for r in slots[:3]})==3 and
            all(r[0]==2 and r[1]>0 and r[2:]==(0,0,0,1) for r in slots[:3]) and slots[3]==(6,0,0,0,0,1))

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        frame=previous(source);reward=owner._reward
        if (not isinstance(reward,BossReward) or type(reward).step is not BossReward.step or
                'step' in vars(reward) or not reward.active or BANK not in dict(relics(reward.p.base))):
            return frame
        original=reward.step
        def step(aid,*,token):
            op=reward.choices.get(aid)
            if not op or op[0]!='proceed':return original(aid,token=token)
            require(reward.active and reward.token==token and reward.p==reward.provider.peek(),'Expired boss reward')
            before=reward.p;env=engine._source._env;raw=81+op[1]
            require(env.steps==before.step_count and env.is_valid(raw) and before.base[322+6*op[1]]==6,
                    'Boss reward exit is not the selected physical row')
            flags=relic_switches().read(env,env.steps)
            copy=env.clone()
            require(copy.step(raw),'Boss exit did not enter the next room')
            forecast=tuple(copy.observe());postflags=relic_switches().read(copy,copy.steps)
            require(copy.steps==env.steps+1 and expected(before.base,forecast,flags,postflags),
                    'Unverified boss chest entry effects')
            after=reward.provider.step(raw)
            require(after.step_count==copy.steps and after.base==forecast and relic_switches().read(env,env.steps)==postflags,
                    'Boss chest entry changed after the physical preview')
            reward.p=after;reward.active=False
        reward.step=step
        return frame
    owner._capture=capture
    return engine
