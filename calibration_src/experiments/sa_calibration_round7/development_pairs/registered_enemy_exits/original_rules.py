"""List original rule fingerprints and branch offsets for the direct-Curl fixtures."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from .source import HERE,campaign

METHODS={
    'powers.CurlUpPower':('onAttacked',),
    'actions.common.GainBlockAction':('update',),
    'actions.common.RemoveSpecificPowerAction':('update',),
    'actions.common.DamageAllEnemiesAction':('update',),
    'monsters.AbstractMonster':('damage','die','updateDeathAnimation'),
    'cards.green.DaggerSpray':('use',),'cards.green.Strike_Green':('use',),
    'cards.colorless.DramaticEntrance':('use',),'cards.green.DieDieDie':('use',)}
def run():
    assert campaign.sha(JAR)==RETAIL
    records={}
    for name,ms in dump(tuple(METHODS)).items():
        methods={}
        for descriptor,ops in ms.items():
            if descriptor.split('(')[0] not in METHODS[name]:continue
            terms=('isDead','isDying','isDeadOrEscaped','triggered','currentHealth','IF_ICMPGE','IFLE','DamageType.NORMAL','NEW com.megacrit.cardcrawl.actions.common.', 'AbstractMonster.damage','AbstractCreature.addBlock','ArrayList.clear')
            refs=[line for line in ops if any(token in line for token in terms)]
            methods[descriptor]=dict(sha256=sha256('\n'.join(ops).encode()).hexdigest(),references=refs)
        assert set(k.split('(')[0] for k in methods)==set(METHODS[name])
        records[name]=methods
    refs=next(iter(records['powers.CurlUpPower'].values()))['references']
    assert any('IF_ICMPGE' in line for line in refs) and any('GainBlockAction' in line for line in refs)
    campaign.write(HERE/'ORIGINAL_RULES.json',dict(retail=RETAIL,methods=records))
if __name__=='__main__':run()
