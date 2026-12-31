"""Execute the retail discard-to-hand action with a UI-only grid recorder."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from experiments.sa_calibration_round6.reference import read,sha,write

HERE=Path(__file__).resolve().parent


def run():
    java=JAR.parent/"jre/bin/java"
    compiler,=[r for r in read(ROOT/"native_fixture_work/BUILD.json")["inputs"] if "ecj-" in r["path"]]
    assert sha(Path(compiler["path"]))==compiler["sha256"] and sha(JAR)==RETAIL
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    extra=("cards.AbstractCard","cards.CardGroup","cards.green.Strike_Green","core.Settings","helpers.CardLibrary",
           "unlock.UnlockTracker","screens.select.GridCardSelectScreen","actions.AbstractGameAction",
           "actions.common.BetterDiscardPileToHandAction","relics.PandorasBox")
    template=(ROOT/"experiments/golden_loot193/HeadlessBoot.java").read_text()
    marker='"characters.AbstractPlayer"'
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        source=directory/"HeadlessBoot.java"
        source.write_text(template.replace(marker,",".join('"'+x+'"' for x in extra)+","+marker))
        def invoke(args):
            result=subprocess.run(args,cwd=directory,text=True,capture_output=True)
            if result.returncode:raise RuntimeError(result.stderr[-2400:]+result.stdout[-600:])
            return result.stdout
        invoke([java,"-jar",compiler["path"],"-1.8","-nowarn","-proc:none","-cp",cp,"-d",directory,
                source,HERE.parent/"neow/RetailBox.java",HERE/"RetailMemories.java"])
        invoke([java,"-cp",f"{directory}:{cp}","HeadlessBoot",JAR,directory/"boot"])
        output=invoke([java,"-Djava.awt.headless=true","-cp",f"{directory/'boot'}:{directory}:{cp}","RetailMemories"])
    assert "MEMORIES 135" in output.splitlines()
    code=dump(("potions.LiquidMemories#use",))
    assert "BetterDiscardPileToHandAction.<init>(II)V" in "\n".join(next(iter(code["potions.LiquidMemories"].values())))
    write(HERE/"ORIGINAL.json",dict(retail_sha256=RETAIL,probe_sha256=sha(HERE/"RetailMemories.java"),
          selected_occurrences=135,min_discard_size=2,max_discard_size=16,choice_count=1,
          assertion="Every chosen physical object in the native grid entered the hand once. Other objects kept their order. Negative costs stayed negative and all other costs became zero."))
    print("135 original physical selections and their costs checked")


if __name__=="__main__":
    run()
