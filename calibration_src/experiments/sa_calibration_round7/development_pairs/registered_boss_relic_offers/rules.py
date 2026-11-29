"""Read original pickup and skipping rules from the installed game without shipping game code."""
from zipfile import ZipFile
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from . import source

def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    methods={'relics.CallingBell':{'onEquip','update'},'screens.select.BossRelicSelectScreen':{'open','noPick'},'rewards.RewardItem':{'claimReward'},
        'ui.buttons.ProceedButton':{'goToNextDungeon'},'ui.FtueTip':{'openScreen','update'},'ui.buttons.GotItButton':{'update'},
        'relics.AbstractRelic':{'onEquip'},'relics.Pear':{'onEquip'},'relics.Nunchaku':{'<init>'},'relics.IncenseBurner':{'<init>'},
        'relics.TinyChest':{'<init>'},'relics.SingingBowl':{'<init>'},'relics.DeadBranch':{'<init>'},'relics.Boot':{'<init>'},'relics.Turnip':{'<init>'}}
    defs=dump(tuple(methods));samples={}
    with ZipFile(JAR) as jar:
        for name,requested in methods.items():
            found={}
            for signature,lines in defs[name].items():
                method=signature.split('(')[0]
                if method in requested:
                    found[signature]=dict(code_digest=sha256('\n'.join(lines).encode()).hexdigest(),operations=len(lines),
                        linked=[s.split(': ',1)[1].split(' ',1)[-1].split('(')[0] for s in lines if 'INVOKE' in s and any(k in s for k in ('getRelic','returnRandomRelic','increaseMaxHp','obtain','FtueTip','isJustPressed','closeCurrentScreen','goToNext','fadeOut'))])
            assert found,name
            samples[name]=dict(class_hash=sha256(jar.read('com/megacrit/cardcrawl/'+name.replace('.','/')+'.class')).hexdigest(),
                            hooks=found,overrides_on_equip='onEquip()V' in defs[name])
    proceed=defs['ui.buttons.ProceedButton'][next(k for k in defs['ui.buttons.ProceedButton'] if k.startswith('goToNextDungeon'))]
    assert any('callingBellCheck' in q for q in proceed) and any('FtueTip.<init>' in q for q in proceed)
    assert any('increaseMaxHp' in q for q in defs['relics.Pear']['onEquip()V'])
    source.campaign.write(source.HERE/'ORIGINAL_RULES.json',dict(retail=RETAIL,classes=samples))
if __name__=='__main__':run()
