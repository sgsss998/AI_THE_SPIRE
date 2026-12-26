"""Store method fingerprints and decisive operations from the two local game distributions."""
import hashlib,subprocess
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL,JAR,ARCHIVE
from ...background_native.offscreen_probe import R6,digest
from .paired import campaign,HERE
def run():
    required={'monsters.ending.SpireShield':('takeTurn(', 'die('),'monsters.ending.SpireSpear':('die(',),
        'powers.SurroundedPower':('onAttackedToChangeDamage(', 'onAttack(',),'monsters.AbstractMonster':('updateDeathAnimation(',),
        'monsters.ending.CorruptHeart':('usePreBattleAction(',),'powers.BeatOfDeathPower':('onAfterUseCard(',),
        'powers.InvinciblePower':('onAttackedToChangeDamage(',),'actions.common.DiscardAtEndOfTurnAction':('update(',)}
    classes=dump(tuple(required));out={}
    for c,keys in required.items():
        for prefix in keys:
            for method,lines in classes[c].items():
                if not method.startswith(prefix):continue
                evidence=[l.strip() for l in lines if any(x in l for x in ('Surrounded','BackAttack','GainBlock','isDead','isDying','isDeadOrEscaped','powers:','clear()','Invincible','BeatOfDeath','damage','Damage','shuffle','amount','onDeath','triggerOnEndOfPlayerTurn'))]
                out[c+'.'+method]=dict(sha256=hashlib.sha256(('\n'.join(lines)+'\n').encode()).hexdigest(),operations=evidence)
    archive=R6/'game/mods/BaseMod.jar';cls='basemod.patches.com.megacrit.cardcrawl.actions.common.DiscardAtEndOfTurnAction.ConsistentEtherealPatch'
    data=subprocess.run([str(JAR.parent/'jre/bin/java'),'-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),'DumpNativeBytecode',str(archive),cls,cls+'$1'],capture_output=True,text=True,check=True).stdout
    assert 'arbitrarySomewhatSeedRelatedNumber' in data and 'fixesEnabled' in data and '55' in data
    campaign.write(HERE/'RULES.json',dict(game=RETAIL,mod_sha256=digest(archive),shipped_methods=out,installed_method_sha256=hashlib.sha256(data.encode()).hexdigest(),
        installed_operations=[l.strip() for l in data.splitlines() if any(x in l for x in ('55','floorNum','Settings.seed','GameActionManager.turn','fixesEnabled','java.util.Random','shuffle','arbitrarySomewhatSeedRelatedNumber'))]))
if __name__=='__main__':run()
