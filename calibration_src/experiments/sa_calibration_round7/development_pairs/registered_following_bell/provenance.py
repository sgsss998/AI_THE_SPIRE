"""Record the method identities and offsets of original Calling Bell draws and screen-selection exclusions."""
import hashlib
from pathlib import Path
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from .source import HERE,files

def run():
    assert files.sha(JAR)==RETAIL
    classes=("relics.CallingBell","dungeons.AbstractDungeon")
    methods=dump(classes)
    lines=methods[classes[0]]["update()V"]
    draws=[int(l.split(":")[0]) for l in lines if "AbstractDungeon.returnRandomScreenlessRelic(" in l]
    key,=(k for k in methods[classes[1]] if k.startswith("returnRandomScreenlessRelic("))
    filtered={l.split("LDC_W ")[-1]:int(l.split(":")[0]) for l in methods[classes[1]][key] if "LDC_W " in l and any(t in l for t in ("Bottled","Whetstone"))}
    assert len(draws)==3 and set(filtered)=={"Bottled Flame","Bottled Lightning","Bottled Tornado","Whetstone"}
    with ZipFile(JAR) as jar:
        class_hash={c:hashlib.sha256(jar.read("com/megacrit/cardcrawl/"+c.replace(".","/")+".class")).hexdigest() for c in classes}
    files.write(HERE/"ORIGINAL_SELECTOR.json",dict(original_game=RETAIL,drew_at_offsets=draws,excluded=filtered,class_sha256=class_hash))
if __name__=="__main__":run()
