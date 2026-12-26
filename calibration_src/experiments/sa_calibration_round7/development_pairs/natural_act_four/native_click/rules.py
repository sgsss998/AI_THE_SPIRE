"""Exercise retail playCard, applyBackAttack and calculateDamage in both directions with and without Intangible."""
from pathlib import Path
import hashlib, json, subprocess
from experiments.ordinary_reward_hooks193.audit import dump, JAR, ARCHIVE, RETAIL
from ....deep_state.gremlin_leader.original import execute
from ....background_native.offscreen_probe import R6

HERE=Path(__file__).resolve().parent

def run():
    lines=execute(HERE/'FacingDamage.java','FacingDamage',('monsters.ending.SpireShield','monsters.ending.SpireSpear','cards.tempCards.Shiv','helpers.input.InputHelper','ui.panels.EnergyPanel','cards.CardQueueItem','stances.NeutralStance','powers.SurroundedPower','powers.IntangiblePlayerPower'))
    data=[t.split('\t')[1:] for t in lines.splitlines() if t.startswith('FACING\t')]
    assert data==[['false','0','true','false','true','10','15'],['false','1','false','true','false','15','10'],['true','0','true','false','true','1','1'],['true','1','false','true','false','1','1']],data
    heads={'characters.AbstractPlayer':'playCard()V','monsters.AbstractMonster':'applyBackAttack()Z'}
    digest=lambda s:hashlib.sha256(s.encode()).hexdigest(); methods=dump(tuple(heads));physical={c:digest('\n'.join(methods[c][m])) for c,m in heads.items()}
    calc=methods['monsters.AbstractMonster']['calculateDamage(I)V'];assert any('1.5' in l for l in calc) and any('applyBackAttack' in l for l in calc)
    mod=R6/'game/mods/CommunicationMod.jar';out=subprocess.run([str(JAR.parent/'jre/bin/java'),'-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),'DumpNativeBytecode',str(mod),'communicationmod.CommandExecutor'],capture_output=True,text=True,check=True).stdout
    play=out.split('METHOD executePlayCommand(',1)[1].split('\nMETHOD ',1)[0]
    assert 'CardQueueItem.<init>' in play and 'flipHorizontal' not in play and 'AbstractPlayer.playCard' not in play
    report=dict(game_sha256=RETAIL,communicationmod_sha256=hashlib.sha256(mod.read_bytes()).hexdigest(),original_methods=physical,original_damage_method=digest('\n'.join(calc)),bridge_method=digest(play),
                columns=['Intangible active','selected slot','facing left','shield back-attack','spear back-attack','shield damage for base 10','spear damage for base 10'],rows=data)
    (HERE/'RULES.json').write_text(json.dumps(report,indent=2)+'\n');print(data)
if __name__=='__main__':run()
