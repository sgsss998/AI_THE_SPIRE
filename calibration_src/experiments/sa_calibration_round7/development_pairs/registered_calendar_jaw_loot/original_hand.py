"""Replay the real hand on turn seven, including a pending Regret when it was present."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import original
from .source import HERE,files

def java():
    text=original.regular.replace(original.java(),"p.hand.size()>=5","p.hand.size()==7")
    return original.regular.replace(text,'p.hand.group.add(CardLibrary.getCopy("Dagger Spray"));',"""
            p.currentBlock=plan.get("block").getAsInt();
            for(JsonElement row:plan.getAsJsonArray("hand")){
                JsonArray c=row.getAsJsonArray();
                p.hand.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(2).getAsBoolean()?1:0,0));
            }
            """)

def control():
    text=original.controller()
    before="if screen!='NONE' or 'play' not in commands or ('Dagger Spray' not in hand or not (root/'finish-card').exists()):continue"
    text=original.regular.replace(text,before,"if screen!='NONE' or 'end' not in commands or not (root/'finish-card').exists() or hand!=[c[0] for c in cfg['hand']]:continue")
    text=original.regular.replace(text,"item=dict(page=screen,enemies=","item=dict(hand=hand,hp=g['current_hp'],page=screen,enemies=")
    return original.regular.replace(text,"            if g['floor']!=cfg['stats'][3]", """            if event and (screen=='GAME_OVER' or g['current_hp']<=0):
                rows.append(dict(screen=screen,hp=g['current_hp'],max_hp=g['max_hp'],floor=g['floor'],gold=g['gold']))
                return finish('settled')
            if g['floor']!=cfg['stats'][3]""")

def run(branch):
    path=HERE/"INPUT_3245.json"
    data=files.read(path)
    traffic=files.read(HERE/"HAND_AND_QUEUE.json")
    held=traffic["pre"]["hand"]
    if "without_regret" in branch:
        held=[x for x in held if x[0]!="Regret"]
    actors=[dict(cls=original.regular.NAMES[m["id"]],alive=m["hp"]>0,hp=m["hp"],block=m["block"],poison=m["powers"].get("POISON",0),stolen=0)
            for m in data["actors"]["rows"]]
    cfg=dict(data["pre"],seed=str(data["job"]["seed"]),actors=actors,hand=held,block=traffic["pre"]["raw_player"][0],choices=["ordinary","potion","card","take0"])
    def setup(folder,display):
        (folder/"start").write_text(json.dumps(dict(cfg,display=display)))
        return ["-Dr7.bowlpurse="+str(folder)]
    with TemporaryDirectory() as tmp:
        td=Path(tmp);code=td/"ReturnedPurse.java";code.write_text(java());peer=td/"peer.py";peer.write_text(control())
        out=original.regular.template.run(data["job"]["seed"],"calendar-original-hand-"+branch,[code],peer,setup)
        out.update(branch=branch,input=files.sha(path),hand_receipt=files.sha(HERE/"HAND_AND_QUEUE.json"),fixture=files.sha(code),controller=files.sha(peer))
    files.write(HERE/f"ORIGINAL_3245_{branch}.json",out)
    print(branch, out["event"], [(x["screen"],x["hp"]) for x in out["rows"]],flush=True)
if __name__=="__main__":
    for branch in sys.argv[1:]:run(branch)
