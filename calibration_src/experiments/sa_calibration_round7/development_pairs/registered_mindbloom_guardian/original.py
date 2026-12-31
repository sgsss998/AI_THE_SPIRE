"""Play Mind Bloom's War option in the original, then reproduce the physical final hit."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from ..registered_adventurer_rewards import original as base
from .source import HERE,files


def java():
    text=base.java()
    start=text.index('            com.megacrit.cardcrawl.events.exordium.DeadAdventurer')
    stop=text.index('            p.currentHealth=saved.',start)
    text=text[:start]+'''            com.megacrit.cardcrawl.events.beyond.MindBloom event=new com.megacrit.cardcrawl.events.beyond.MindBloom();
            ev.event=event;JsonObject saved=plan.getAsJsonObject("event");
            field(AbstractDungeon.class,"cardUpgradedChance").setFloat(null,0.25f);
            p.masterDeck.clear();
            for(JsonElement value:saved.getAsJsonArray("deck")){JsonArray c=value.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
'''+text[stop:]
    for local in ('h','c'):
        expression='(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+'+local+'.get(0).getAsString()).newInstance()'
        text=base.replace(text,expression,'RelicLibrary.getRelic('+local+'.get(0).getAsString()).makeCopy()')
    text=base.replace(text,'item.counter=h.get(1).getAsInt()-1','item.counter=h.get(1).getAsInt()')
    text=base.replace(text,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())')
    text=base.replace(text,'m.currentHealth=1;m.currentBlock=0;', '''m.powers.clear();m.currentHealth=14;m.currentBlock=0;
                m.addPower(new com.megacrit.cardcrawl.powers.SharpHidePower(m,4));
                m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,-1));
                m.addPower(new com.megacrit.cardcrawl.powers.WeakPower(m,1,false));
                m.addPower(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,6));''')
    text=base.replace(text,'            p.hand.clear();','''            p.powers.clear();p.currentBlock=8;
            p.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(p,3));
            p.addPower(new com.megacrit.cardcrawl.powers.DexterityPower(p,2));
            p.addPower(new com.megacrit.cardcrawl.powers.AfterImagePower(p,1));
            p.hand.clear();''')
    return text


def run(branch):
    path=HERE/'INPUT_5192.json';data=files.read(path)
    options={'relic':['ordinary','relic:Pocketwatch','potion','card','take0'],
             'card':['card','back','potion','card','take2','ordinary','relic:Pocketwatch']}
    assert data['finish']['actors']['rows'][0]['hp']==14 and data['finish']['hand'][6][:2]==['Dagger Spray',0]
    assert data['finish']['battle_raw'][2]==8 and data['finish']['battle_raw'][93]==3
    cfg=dict(data['before'],seed=str(data['job']['seed']),event=data['event']['snapshot'],
             encounter='The Guardian',monster='TheGuardian',enemy_count=1,choices=options[branch])
    def setup(directory,display):
        (directory/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(directory)]
    with TemporaryDirectory() as tmp:
        directory=Path(tmp);code=directory/'ReturnedPurse.java';peer=directory/'peer.py'
        code.write_text(java());peer.write_text(base.peer())
        record=base.elite.native.run(data['job']['seed'],'mindbloom-guardian-'+branch,[code],peer,setup)
        record.update(input=files.sha(path),fixture=files.sha(code),peer=files.sha(peer))
    files.write(HERE/f'ORIGINAL_5192_{branch}.json',record)
    print(branch,record['status'],record['event'],record['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for branch in sys.argv[1:]:run(branch)
