"""End turn in the original ordinary encounter and independently exercise the Stone Calendar trigger."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_bowl_enemy_rewards import original as regular
from .source import HERE, files

def java():
    text = regular.java()
    text = regular.replace(text, "else {m.currentHealth=1;m.currentBlock=0;m.healthBarUpdatedEvent();}", """
                else {
                    JsonObject x=foes.get(j).getAsJsonObject();
                    m.currentHealth=x.get("hp").getAsInt();m.currentBlock=x.get("block").getAsInt();m.powers.clear();
                    if(x.get("poison").getAsInt()>0)m.powers.add(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,x.get("poison").getAsInt()));
                    m.healthBarUpdatedEvent();
                }""")
    return regular.replace(text, "if(!room.rewards.isEmpty())", """
            com.megacrit.cardcrawl.actions.GameActionManager.turn=7;
            if(p.getRelic("StoneCalendar").counter!=7)throw new IllegalStateException("Calendar did not reach 7");
            if(!room.rewards.isEmpty())""")

def controller():
    return regular.replace(regular.peer(), "cmd='play '+str(hand.index('Dagger Spray')+1)", "cmd='end'")

def run(branch):
    src = HERE / "INPUT_3245.json"
    data = files.read(src)
    actors = [dict(cls=regular.NAMES[m["id"]], alive=m["hp"]>0, hp=m["hp"], block=m["block"],
                   poison=m["powers"].get("POISON", 0) if branch!="calendar_only" else 0, stolen=0)
              for m in data["actors"]["rows"]]
    choices = ["ordinary","potion","card","take0"] if branch=="claims" else ["card","back","potion","ordinary"]
    cfg=dict(data["pre"], seed=str(data["job"]["seed"]), actors=actors, choices=choices)
    def setup(folder,display):
        (folder/"start").write_text(json.dumps(dict(cfg,display=display)))
        return ["-Dr7.bowlpurse="+str(folder)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);code=folder/"ReturnedPurse.java";code.write_text(java())
        peer=folder/"peer.py";peer.write_text(controller())
        result=regular.template.run(data["job"]["seed"],"calendar-worm-"+branch,[code],peer,setup)
        result.update(input=files.sha(src),fixture=files.sha(code),controller=files.sha(peer),branch=branch)
    files.write(HERE/f"ORIGINAL_3245_{branch}.json",result)
    print(branch,result["status"],result["event"],result["rows"][0]["rewards"],flush=True)
if __name__ == "__main__":
    for b in sys.argv[1:]:run(b)
