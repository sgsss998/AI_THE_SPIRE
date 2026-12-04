from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ....liquid_memories import original as base
from experiments.ordinary_reward_hooks193.audit import dump

HERE=Path(__file__).resolve().parent


def run():
    jar=base.JAR;java=jar.parent/'jre/bin/java'
    compiler,=[r for r in base.read(base.ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert base.sha(Path(compiler['path']))==compiler['sha256'] and base.sha(jar)==base.RETAIL
    cp=f"{jar}:{jar.parent/'ModTheSpire.jar'}"
    helper=base.HERE/'RetailMemories.java'
    extra=("cards.AbstractCard","cards.CardGroup","cards.green.Strike_Green","core.Settings","helpers.CardLibrary",
           "unlock.UnlockTracker","screens.select.GridCardSelectScreen","actions.AbstractGameAction",
           "actions.common.BetterDiscardPileToHandAction","relics.PandorasBox")
    template=(base.ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    mark='"characters.AbstractPlayer"'
    def invoke(args,work):
        p=subprocess.run(args,cwd=work,capture_output=True,text=True)
        if p.returncode:raise RuntimeError(p.stderr[-1500:]+p.stdout[-500:])
        return p.stdout
    with TemporaryDirectory() as temp:
        d=Path(temp);source=d/'HeadlessBoot.java';source.write_text(template.replace(mark,','.join('"'+x+'"' for x in extra)+','+mark))
        invoke([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,source,
                base.HERE.parent/'neow/RetailBox.java',helper,HERE/'RetailDouble.java'],d)
        invoke([java,'-cp',f'{d}:{cp}','HeadlessBoot',jar,d/'boot'],d)
        out=invoke([java,'-Djava.awt.headless=true','-cp',f"{d/'boot'}:{d}:{cp}",'RetailDouble'],d)
    total=sum(n*(n-1) for n in range(3,11))
    assert f'DOUBLE {total}' in out.splitlines()
    rules={
        'actions.unique.NightmareAction#update':('HandCardSelectScreen.open','NightmarePower.<init>','CardGroup.addToHand'),
        'powers.NightmarePower#atStartOfTurn':('MakeTempCardInHandAction','amount:I'),
        'actions.unique.ForethoughtAction#update':('HandCardSelectScreen.open','freeToPlayOnce','moveToBottomOfDeck'),
        'screens.select.HandCardSelectScreen#selectHoveredCard':('CardGroup.addToTop','selectedCards','hoveredCard'),
        'potions.LiquidMemories#use':('BetterDiscardPileToHandAction.<init>(II)V',),
        'screens.select.GridCardSelectScreen#update':('java.util.ArrayList.contains','java.util.ArrayList.remove','closeCurrentScreen'),
    }
    methods={}
    for key,terms in rules.items():
        cl,fn=key.split('#');rows=dump((key,))[cl];_,op=next(iter(rows.items()));code='\n'.join(op)
        assert all(t in code for t in terms),(key,terms)
        methods[key]=sha256(code.encode()).hexdigest()
    return dict(jar=base.RETAIL,original_double_selections=total,source_sha256=base.sha(HERE/'RetailDouble.java'),
                helper_sha256=base.sha(helper),methods=methods)

if __name__=='__main__':base.write(HERE/'ORIGINAL.json',run())
