"""Keep selected anchors and hashes for the exact retail methods involved in board outcomes."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .positions import HERE,campaign

METHODS={
    'events.shrines.GremlinMatchGame':{'initializeCards':('onPreviewObtainCard','makeStatEquivalentCopy'),
        'updateMatchGameLogic':('cardID','ShowCardAndObtainEffect.<init>')},
    'vfx.cardManip.ShowCardAndObtainEffect':{'<init>':('Omamori','getRelic'),'update':('onObtainCard','onMasterDeckChange','masterDeck')},
    'relics.FrozenEgg2':{'onPreviewObtainCard':('onObtainCard',),'onObtainCard':('CardType.POWER','canUpgrade','upgrade()')},
    'relics.MoltenEgg2':{'onPreviewObtainCard':('onObtainCard',),'onObtainCard':('CardType.ATTACK','canUpgrade','upgrade()')},
    'relics.DarkstonePeriapt':{'onObtainCard':('CardColor.CURSE','BIPUSH 6','increaseMaxHp')},
    'relics.CeramicFish':{'onObtainCard':('BIPUSH 9','gainGold')},
    'relics.Omamori':{'use':('counter','ISUB')},
    'cards.curses.Parasite':{'onRemoveFromMasterDeck':('decreaseMaxHealth',)},
}
def run():
    sources=dump(tuple(METHODS));rows=[]
    for cls,methods in METHODS.items():
        for method,anchors in methods.items():
            for sig,body in sources[cls].items():
                if sig.split('(')[0]!=method:continue
                selected=[l for l in body if any(k in l for k in anchors)]
                if selected:
                    rows.append(dict(original_class=cls,method=sig,method_sha256=sha256('\n'.join(body).encode()).hexdigest(),relevant=selected))
    return dict(jar_sha256=RETAIL,methods=rows)
if __name__=='__main__':campaign.write(HERE/'ORIGINAL_METHODS.json',run())
