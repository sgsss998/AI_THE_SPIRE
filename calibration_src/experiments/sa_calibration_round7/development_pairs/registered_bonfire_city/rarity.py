from hashlib import sha256
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from . import source
NAMES={'AscendersBane':'cards.curses.AscendersBane','Strike_G':'cards.green.Strike_Green','Defend_G':'cards.green.Defend_Green',
 'Survivor':'cards.green.Survivor','Neutralize':'cards.green.Neutralize','Terror':'cards.green.Terror','Dagger Spray':'cards.green.DaggerSpray',
 'Backflip':'cards.green.Backflip','Skewer':'cards.green.Skewer','Malaise':'cards.green.Malaise','Crippling Poison':'cards.green.CripplingPoison',
 'Predator':'cards.green.Predator','Noxious Fumes':'cards.green.NoxiousFumes','Ghostly':'cards.colorless.Apparition'}
def run():
    src=source.campaign.read(source.HERE/'CASE.json');assert set(NAMES)=={r[0] for r in src['after']['master']}
    assert source.campaign.sha(JAR)==RETAIL
    cls='events.shrines.Bonfire';classes=dump((*NAMES.values(),cls,'cards.CardGroup'));cards={}
    with ZipFile(JAR) as jar:
        for face,k in NAMES.items():
            c=classes[k]['<init>()V'];assert any(x.endswith('LDC '+face) for x in c),(face,k)
            ids=[x for x in c if '$CardRarity.' in x];assert len(ids)==1
            tier=ids[0].split('$CardRarity.')[1].split(':')[0].lower()
            cards[face]=dict(cls=k,tier=tier,jar_class=sha256(jar.read('com/megacrit/cardcrawl/'+k.replace('.','/')+'.class')).hexdigest(),
                       constructor=sha256('\n'.join(c).encode()).hexdigest(),rarity_field=ids[0])
    methods={}
    for k,lst in {cls:('buttonEffect(I)V','update()V','setReward(Lcom/megacrit/cardcrawl/cards/AbstractCard$CardRarity;)V'),
            'cards.CardGroup':('getPurgeableCards()Lcom/megacrit/cardcrawl/cards/CardGroup;','getGroupWithoutBottledCards(Lcom/megacrit/cardcrawl/cards/CardGroup;)Lcom/megacrit/cardcrawl/cards/CardGroup;')}.items():
        for name in lst:
            code=classes[k][name]
            methods[k+'#'+name]=dict(sha256=sha256('\n'.join(code).encode()).hexdigest(),count=len(code),refs=[s for s in code if any(w in s for w in
                ('increaseMaxHp','AbstractPlayer.heal','getPurgeableCards','getGroupWithoutBottledCards','Bonfire.setReward','CardGroup.removeCard','GridCardSelectScreen.open'))])
    source.campaign.write(source.HERE/'RARITIES.json',dict(jar=RETAIL,cards=cards,methods=methods));print(cards['Ghostly'],flush=True)
if __name__=='__main__':run()
