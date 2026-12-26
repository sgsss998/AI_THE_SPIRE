"""Read original wheel roll, purge restrictions, selection preview and physical removal."""
from zipfile import ZipFile
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from . import source

def run():
    groups={'events.shrines.GremlinWheelGame':['buttonEffect','preApplyResult','applyResult','purgeLogic'],
        'cards.CardGroup':['getPurgeableCards','getGroupWithoutBottledCards','removeCard'],
        'screens.select.GridCardSelectScreen':['update','open']}
    defs=dump(tuple(groups));assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    out={}
    with ZipFile(JAR) as jar:
        for cls,names in groups.items():
            methods={key:dict(hash=sha256('\n'.join(v).encode()).hexdigest(),original_operation_count=len(v),
                references=[x.split(': ',1)[1] for x in v if any(s in x for s in ('random(II)','getPurgeableCards','getGroupWithoutBottledCards','removeCard','forPurge','canCancel','confirmScreenUp','CurseOfTheBell','AscendersBane','Necronomicurse','inBottle','selectedCards','CardGroup.getTopCard'))])
                for key,v in defs[cls].items() if key.split('(')[0] in names}
            assert names and len(methods)>=len(names)
            out[cls]=dict(hash=sha256(jar.read('com/megacrit/cardcrawl/'+cls.replace('.','/')+'.class')).hexdigest(),methods=methods)
    wheel=defs['events.shrines.GremlinWheelGame']
    assert sum('Random.random(II)' in x for x in wheel['buttonEffect(I)V'])==1
    assert any('CardGroup.getPurgeableCards' in x for x in wheel['applyResult()V'])
    assert any('CardGroup.getGroupWithoutBottledCards' in x for x in wheel['applyResult()V'])
    assert any('CardGroup.removeCard' in x for x in wheel['purgeLogic()V'])
    source.campaign.write(source.HERE/'ORIGINAL_RULES.json',dict(retail=RETAIL,classes=out))
if __name__=='__main__':run()
