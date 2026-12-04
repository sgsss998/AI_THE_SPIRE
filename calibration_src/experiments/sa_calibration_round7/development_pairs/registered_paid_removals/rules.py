from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from . import source

def run():
    names=('events.city.Beggar','events.exordium.Cleric','cards.CardGroup','relics.DuVuDoll','cards.curses.Parasite')
    classes=dump(names);files={}
    def save(cls,name,terms=()):
        lines=classes[cls][name]
        assert all(any(term in l for l in lines) for term in terms)
        return dict(sha256=sha256('\n'.join(lines).encode()).hexdigest(),instructions=lines)
    for cls in names[:2]:
        files[cls]={m:save(cls,m,terms) for m,terms in [
            ('buttonEffect(I)V',('loseGold(I)V','getPurgeableCards','getGroupWithoutBottledCards','GridCardSelectScreen.open')),
            ('update()V',('CardGroup.removeCard',))]}
    assert any('GAVE_MONEY' in s for s in files[names[0]]['buttonEffect(I)V']['instructions'])
    assert any('openMap()' in s for s in files[names[0]]['update()V']['instructions'])
    assert not any('openMap()' in s for s in files[names[1]]['update()V']['instructions'])
    for cls,methods in [(names[2],('getPurgeableCards()Lcom/megacrit/cardcrawl/cards/CardGroup;','getGroupWithoutBottledCards(Lcom/megacrit/cardcrawl/cards/CardGroup;)Lcom/megacrit/cardcrawl/cards/CardGroup;')),
                        (names[3],('onMasterDeckChange()V',)),(names[4],('onRemoveFromMasterDeck()V',))]:
        files[cls]={method:save(cls,method) for method in methods}
    for methods in files.values():
        for record in methods.values():
            lines=record.pop('instructions')
            record['instruction_count']=len(lines)
            record['references']=[line for line in lines if any(t in line for t in (
                'loseGold(I)V','getPurgeableCards','getGroupWithoutBottledCards','GridCardSelectScreen.open',
                'openMap()V','GAVE_MONEY','CardGroup.removeCard','decreaseMaxHealth','curseCount'))]
    source.campaign.write(source.HERE/'RULES.json',dict(game=RETAIL,classes=files))
if __name__=='__main__':run()
