"""Verify retail class instructions, archived public quotes and independent old/new Env.step outcomes."""
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile
from hashlib import sha256

from experiments.policy_neow_opening import NeowPolicySession
from experiments.policy_neow_opening.verify import ARCHIVE, ROOT, expected, openings
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from .session import BUILD, HERE, NeowRulesShopSession

JAR = ROOT/'native_runtime/compact_native_004/game/desktop-1.0.jar'
CLASSES = {
    'neow/NeowReward':'ed2915712a0052e960003bc885f4ecb61cc03a86886fde5be16c469a28558459',
    'core/AbstractCreature':'deb9181d94c842a5dc1ae56b50c115925a4fbc086f682b53e5eca3a686f1fbb6',
}
REGULAR = [(0,112),(1,112),(2,112),(3,112),(5,111),(6,112),(39,112),(15,112),(20,112)]


def run_bytecode():
    with ZipFile(JAR) as z:
        for name, target in CLASSES.items():
            assert sha256(z.read('com/megacrit/cardcrawl/'+name+'.class')).hexdigest()==target
    cmd=[str(JAR.parent/'jre/bin/java'),'-cp',
         str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),
         'DumpNativeBytecode',str(JAR),'com.megacrit.cardcrawl.neow.NeowReward',
         'com.megacrit.cardcrawl.core.AbstractCreature#increaseMaxHp|decreaseMaxHealth']
    output = subprocess.check_output(cmd,text=True)
    for pattern in ['39: I2F\n40: LDC 0.1\n42: FMUL\n43: F2I\n44: PUTFIELD com.megacrit.cardcrawl.neow.NeowReward.hp_bonus:I',
        '75: GETFIELD com.megacrit.cardcrawl.neow.NeowReward.hp_bonus:I\n78: INVOKEVIRTUAL com.megacrit.cardcrawl.characters.AbstractPlayer.decreaseMaxHealth(I)V',
        '98: BIPUSH 10\n100: IDIV\n101: ICONST_3\n102: IMUL\n103: GETSTATIC com.megacrit.cardcrawl.cards.DamageInfo$DamageType.HP_LOSS:',
        '580: GETFIELD com.megacrit.cardcrawl.neow.NeowReward.hp_bonus:I\n583: ICONST_1\n584: INVOKEVIRTUAL com.megacrit.cardcrawl.characters.AbstractPlayer.increaseMaxHp(IZ)V',
        '793: GETFIELD com.megacrit.cardcrawl.neow.NeowReward.hp_bonus:I\n796: ICONST_2\n797: IMUL\n798: ICONST_1\n799: INVOKEVIRTUAL com.megacrit.cardcrawl.characters.AbstractPlayer.increaseMaxHp(IZ)V',
        '40: IADD\n41: PUTFIELD com.megacrit.cardcrawl.core.AbstractCreature.maxHealth:I',
        '106: ILOAD_1\n107: ICONST_1\n108: INVOKEVIRTUAL com.megacrit.cardcrawl.core.AbstractCreature.heal(IZ)V',
        '20: ISUB\n21: PUTFIELD com.megacrit.cardcrawl.core.AbstractCreature.maxHealth:I',
        '50: GETFIELD com.megacrit.cardcrawl.core.AbstractCreature.maxHealth:I\n53: PUTFIELD com.megacrit.cardcrawl.core.AbstractCreature.currentHealth:I']:
        assert pattern in output,pattern
    return CLASSES


def amounts(hp,max_hp,bonus,cost):
    # Retail integer instructions, then HP-trimming and the healing effect of increasing max HP.
    tenth = max_hp//10
    if cost==3:
        max_hp -= tenth
        hp=min(hp,max_hp)
    if cost==6:
        hp -= hp//10*3
    gain = tenth if bonus==9 else 2*tenth if bonus==18 else 0
    return [hp+gain,max_hp+gain,(0 if cost==4 else 99)+{16:250,11:100}.get(bonus,0)]


def totals(env):
    return list(map(int,env.observe()[:3]))


def act(env,f,aid):
    return env.step(aid,frame_id=f.frame_id,action_version=f.action_version)


def run():
    classes=run_bytecode()
    corrected=NeowRulesShopSession()
    primary=corrected._core._session
    module=primary.neow_module
    env=NeowPolicySession(delegate=corrected)
    boundary=[]
    for hp,max_hp in [(1,9),(9,19),(10,20),(19,66),(20,66),(59,66),(60,66),(65,66),(66,66),(71,71)]:
        for bonus,cost in [(16,3),(16,6),(9,2),(18,4),(18,6),(11,2)]:
            ref=module.make_case(hp,max_hp,bonus,cost)
            new=module.make_case(hp,max_hp,bonus,cost)
            assert ref.steps==new.steps==0 and list(ref.observe())==list(new.observe())
            assert ref.step(83) and module.step(new,83)
            assert new.steps==ref.steps==1 and not new.done and totals(new)==amounts(hp,max_hp,bonus,cost)
            if bonus not in (9,18) and cost not in (3,6):
                assert list(ref.observe())==list(new.observe()) and list(ref.mask())==list(new.mask())
            boundary.append(dict(before=[hp,max_hp],wire=[bonus,cost],legacy=totals(ref),patched=totals(new)))
    # Frozen upper-layer old baseline is explicitly distinct. Use real, unaltered starting positions.
    natural=[]
    for seed,aid in REGULAR:
        start=env.reset(seed)
        original=primary._backend.Env()
        original.reset(seed,20,True,'SILENT')
        assert list(original.observe())==list(primary._env.observe())
        source_id=env._source.frame_id
        assert corrected.has_verified_neow_hp_rules(source_id)
        f=act(env,start,110)
        k=322+6*(aid-110)
        bonus,cost=map(int,f.state.vector[k+1:k+3])
        event=original.step(81+aid-110)
        assert event
        if bonus==17:
            assert not f.supported_actions[aid]
            try:
                act(env,f,aid)
            except UnverifiedSemanticsError:
                pass
            else:
                raise AssertionError('Two-transforms must remain quarantined')
            assert primary._env.steps==0
            natural.append(dict(seed=seed,aid=aid,wire=[bonus,cost],status='quarantined_transform_two'))
            continue
        assert f.supported_actions[aid]
        after=act(env,f,aid)
        assert after.engine_steps==1 and totals(primary._env)==amounts(59,66,bonus,cost)
        assert not corrected.has_verified_neow_hp_rules(source_id)
        try:
            act(env,f,aid)
        except StaleFrameError:
            pass
        else:
            raise AssertionError('Stale option reapplied')
        natural.append(dict(seed=seed,aid=aid,wire=[bonus,cost],after_page=after.page,
                            legacy=totals(original),patched=totals(primary._env),engine_steps=after.engine_steps))
    native=[]
    for game,src in openings():
        selected=[]
        for slot,label in enumerate(game['choice_list']):
            bonus,cost,terms,_,_ = expected(label.lower(),game['gold'])
            if bonus not in (9,18) and cost not in (3,6):continue
            if cost==6: assert terms['hp_loss']==game['current_hp']//10*3
            if cost==3: assert terms['max_hp_delta']==-(game['max_hp']//10)
            if bonus in (9,18):assert terms['max_hp_delta']==(game['max_hp']//10)*(2 if bonus==18 else 1)
            selected.append([slot,label])
        native.append(dict(seed=game['seed'],evidence=src['kind'],hp_offers=selected))
    return dict(backend_sha256=BUILD,retail_class_sha256=classes,training_eligible=False,
                new_live_games=0,native_opening_quotes=native,boundary=boundary,natural=natural,
                differing_boundary=sum(x['legacy']!=x['patched'] for x in boundary))


if __name__=='__main__':
    (HERE/'RESULT.json').write_text(json.dumps(run(),ensure_ascii=False,indent=2)+'\n')
