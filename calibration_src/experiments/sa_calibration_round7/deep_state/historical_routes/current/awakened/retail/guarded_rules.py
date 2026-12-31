"""Verify the original game grants and clears both low-level powers together."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.sa_calibration_round7.deep_state.historical_routes.current.first import write
from .compare import HERE

def run():
    cls='monsters.beyond.AwakenedOne';code=dump((cls,'powers.RegenerateMonsterPower'))[cls]
    checks=[('usePreBattleAction()',('RegenerateMonsterPower','CuriosityPower','UnawakenedPower')),
            ('damage(',('LDC Curiosity','LDC Unawakened','halfDead','remove()V')),
            ('die()',('cannotLose','Cultist','EscapeAction','onFinalBossVictoryLogic')),
            ('takeTurn()',('LDC REBIRTH','ChangeStateAction'))]
    hashes={}
    for head,marks in checks:
        name,lines=next((n,ls) for n,ls in code.items() if n.startswith(head))
        for m in marks:assert any(m in l for l in lines),(name,m)
        hashes[name]=dict(sha256=sha256('\n'.join(lines).encode()).hexdigest(),markers=marks)
    write(HERE/'ORIGINAL_RULES.json',dict(jar=RETAIL,methods=hashes,
        note='The retail boss grants Curiosity and Unawakened together, removes both during the first fatal damage, and requests EscapeAction for the surviving Cultists after true death.'))
if __name__=='__main__':run()
