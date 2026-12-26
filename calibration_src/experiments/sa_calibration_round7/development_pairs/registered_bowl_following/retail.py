"""Let a real A20 Guardian or two Fungi Beasts generate their loot from the captured pre-kill streams."""
from pathlib import Path
from tempfile import TemporaryDirectory
from . import capture
from ..registered_looter_bowl import original as template
import json,sys

def replace(text,old,new):
    if text.count(old)!=1:raise ValueError(old)
    return text.replace(old,new)

def java_text(boss):
    code=(template.HERE/'ReturnedPurse.java').read_text()
    code=replace(code,'AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Looter");',
       'AbstractDungeon.bossKey="The Guardian";AbstractDungeon.bossList.clear();AbstractDungeon.bossList.add("The Guardian");' if boss else
       'AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("2 Fungi Beasts");')
    if boss:code=replace(code,'node.room=new MonsterRoom();','node.room=new MonsterRoomBoss();')
    start=code.index('            Looter thief=');end=code.index('            phase=2;',start)
    code=code[:start]+code[end:]
    start=code.index('            field(Looter.class,');end=code.index('            p.hand.clear();',start)
    expect='TheGuardian' if boss else 'FungiBeast'
    n=1 if boss else 2
    code=code[:start]+f"""            if(room.monsters.monsters.size()!={n})throw new IllegalStateException("Wrong room");
            for(com.megacrit.cardcrawl.monsters.AbstractMonster m:room.monsters.monsters){{
                if(!m.id.equals("{expect}"))throw new IllegalStateException("Unexpected "+m.id);
                m.currentHealth=1;m.currentBlock=0;m.healthBarUpdatedEvent();
            }}
"""+code[end:]
    return code if boss else replace(code,'p.hand.group.add(CardLibrary.getCopy("Strike_G"))','p.hand.group.add(CardLibrary.getCopy("Dagger Spray"))')
def peer_text(boss):
    peer=template.controls()
    peer=replace(peer,"            if g['floor']!=cfg['stats'][3]:continue","            if g['floor']!=cfg['stats'][3] and not (rows and len(rows)==len(inputs)):continue")
    if boss:peer=replace(peer,"('CARD_REWARD','COMBAT_REWARD','MAP')","('CARD_REWARD','COMBAT_REWARD','CHEST')")
    if not boss:
        peer=replace(peer,"hand!=['Strike_G']","hand!=['Dagger Spray']")
        peer=replace(peer,"cmd='play 1 0'","cmd='play 1'")
    return peer

def run(i,name):
    boss=i==1096
    pos=capture.campaign.read(capture.HERE/f'GENERATE_{i}.json')
    actions=({'bowl':['ordinary','card','back','card','bowl','leave'],'card':['card','take0','ordinary','leave'],'pass':['leave']} if boss else
             {'bowl':['potion','try0','card','back','card','bowl','leave'],'card':['potion','card','try0','take0','drop0','leave'],
             'pass':['potion','drop0','leave'],'take1':['potion','card','take1','leave'],'take2':['potion','card','take2','leave']})[name]
    if not boss:actions=['ordinary',*actions]
    cfg=dict(pos,seed=str(pos['job']['seed']),choices=actions,streams=pos['words'])
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as t:
        folder=Path(t);java=folder/'ReturnedPurse.java';peer=folder/'peer.py'
        java.write_text(java_text(boss));peer.write_text(peer_text(boss))
        result=template.run(pos['job']['seed'],f'bowl-next-{i}-{name}',[java],peer,prepare)
        result.update(source=capture.campaign.sha(capture.HERE/f'GENERATE_{i}.json'),original_jar=result['source'],peer=capture.campaign.sha(peer))
    capture.campaign.write(capture.HERE/f'ORIGINAL_{i}_{name}.json',result)
    print(i,name,result['rows'][0]['options'],result['rows'][-1]['screen'],flush=True)
if __name__=='__main__':
    for name in sys.argv[2:]:run(int(sys.argv[1]),name)
