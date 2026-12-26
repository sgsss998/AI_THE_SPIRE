"""Read actual card IDs and rarities from the installed retail build and run its event rules."""
import re
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL, JAR
from experiments.sa_calibration_round6.reference import write, sha
from ..grids.colorless import COLORLESS

HERE = Path(__file__).resolve().parent
BASE = ('Strike_Green','Defend_Green','Survivor','Neutralize','Slice')

def catalogue():
    assert sha(JAR) == RETAIL
    names = dump(('helpers.CardLibrary',))['helpers.CardLibrary']['addColorlessCards()V']
    classes = [line.split('NEW com.megacrit.cardcrawl.',1)[1] for line in names if ': NEW com.megacrit.cardcrawl.cards.colorless.' in line]
    all_classes = tuple(classes) + tuple('cards.green.' + name for name in BASE)
    definitions = dump(all_classes)
    cards = {}
    with ZipFile(JAR) as jar:
        for cls in all_classes:
            methods = definitions[cls]
            init = methods['<init>()V']
            identifies = next(i for i,v in enumerate(init) if 'AbstractCard.<init>(' in v)
            args = init[:identifies]
            identifier = next(re.split(r': LDC(?:_W)? ',s)[1] for s in args if re.search(r': LDC(?:_W)? ',s))
            tier, = [s.split('$CardRarity.')[1].split(':')[0].lower() for s in args if '$CardRarity.' in s]
            if cls in classes and identifier not in COLORLESS:
                continue
            assert not any(k.startswith('onRemoveFromMasterDeck(') for k in methods)
            assert identifier not in cards
            cards[identifier]=dict(tier=tier, source_class=cls, constructor_argument=next(s for s in args if '$CardRarity.' in s),
                                   sha256=sha256(jar.read('com/megacrit/cardcrawl/'+cls.replace('.','/')+'.class')).hexdigest())
    assert {k for k,v in cards.items() if 'colorless.' in v['source_class']}==COLORLESS
    return dict(jar_sha256=RETAIL, cards=cards)

if __name__=='__main__':
    write(HERE/'RETAIL_CARDS.json',catalogue())
