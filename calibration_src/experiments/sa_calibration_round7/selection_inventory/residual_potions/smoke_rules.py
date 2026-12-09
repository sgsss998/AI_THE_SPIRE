"""Pin the exact rule that makes time pass without a further hand-selection input."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from ...campaign import write
from .session import HERE
def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    spec={'potions.SmokeBomb':['canUse()Z','use('],'characters.AbstractPlayer':['updateEscapeAnimation()V'],
        'rooms.AbstractRoom':['update()V','endBattle()V'],'screens.CombatRewardScreen':['openCombat(Ljava/lang/String;Z)V']}
    mats=dump(tuple(spec));ret={}
    for cls,keys in spec.items():
        for method,body in mats[cls].items():
            if not any(method.startswith(k) for k in keys):continue
            lines=body
            if cls.startswith(('rooms.','screens.')):
                marks=[i for i,l in enumerate(body) if '.smoked' in l or 'RewardScreen.openCombat' in l or 'ProceedButton.show' in l or '.setupItemReward' in l]
                lines=[l for i,l in enumerate(body) if any(abs(j-i)<4 for j in marks)]
            ret[cls+'.'+method]=dict(sha256=sha256('\n'.join(body).encode()).hexdigest(),relevant_bytecode=lines)
    write(HERE/'SMOKE_RULES.json',dict(jar_sha256=RETAIL,methods=ret))
if __name__=='__main__':run()
