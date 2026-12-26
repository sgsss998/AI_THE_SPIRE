import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    plan=json.loads((root/"plan").read_bytes())
    buffer=b"";last=None;rows=[];started=False;poll=0;until=time.monotonic()+110
    selector=selectors.DefaultSelector();selector.register(sys.stdin,selectors.EVENT_READ)
    def save(status,error=None):
        p=root/"result.tmp";p.write_text(json.dumps(dict(status=status,error=error,rows=rows,last=last)));p.replace(root/"result")
    print("ready",flush=True)
    while time.monotonic()<until:
        if time.monotonic()>poll:print("state",flush=True);poll=time.monotonic()+1
        if not selector.select(.2):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b"\n" in buffer:
            line,_,buffer=buffer.partition(b"\n")
            try:msg=json.loads(line)
            except ValueError:continue
            if msg.get("error"):return save("failed",msg["error"])
            if not msg.get("ready_for_command"):continue
            rights=msg["available_commands"]
            if not msg.get("in_game"):
                if not started and "start" in rights:
                    print("start THE_SILENT 20 "+plan["display"],flush=True);started=True
                continue
            if not (root/"objects").is_file():continue
            obj=json.loads((root/"objects").read_bytes());g=msg["game_state"];screen=g["screen_type"];ss=g["screen_state"]
            if obj["act"]!=g["act"] or (screen in ("COMBAT_REWARD","CARD_REWARD","BOSS_REWARD") and screen!=obj["screen"]):continue
            if screen not in ("COMBAT_REWARD","CARD_REWARD","BOSS_REWARD","MAP"):continue
            now=dict(screen=screen,floor=g["floor"],act=g["act"],hp=g["current_hp"],max_hp=g["max_hp"],gold=g["gold"],
                     deck=[[c["id"],c["upgrades"],c["uuid"]] for c in g["deck"]],relics=[[r["id"],r["counter"]] for r in g["relics"]],
                     belt=[[p["id"],p["can_use"],p["can_discard"]] for p in g["potions"]],keys=obj["keys"],
                     shelf=[x["id"] for x in ss.get("relics",[])],rewards=ss.get("rewards",[]),
                     cards=[[c["id"],c["upgrades"]] for c in ss.get("cards",[])],rights=rights,options=g.get("choice_list",[]),streams=obj["streams"])
            if now==last:continue
            if len(rows)==len(plan["actions"]):
                if screen!="MAP" or g["act"]!=2:continue
                rows.append(now);return save("settled")
            label=plan["actions"][len(rows)]
            if label=="house":
                if screen!="BOSS_REWARD":continue
                cmd="choose "+str(now["shelf"].index("Tiny House"))
            elif label in ("card","ordinary","potion","leave"):
                if screen!="COMBAT_REWARD":continue
                if label=="leave":cmd="proceed"
                else:
                    kind={"card":"CARD","ordinary":"GOLD","potion":"POTION"}[label]
                    j=next((j for j,x in enumerate(now["rewards"]) if x["reward_type"]==kind),None)
                    if j is None:continue
                    cmd="choose "+str(j)
            elif label in ("take0","back"):
                if screen!="CARD_REWARD":continue
                cmd="choose 0" if label=="take0" else "skip"
            if cmd.split()[0] not in rights:continue
            last=now;rows.append(dict(now,label=label,cmd=cmd));save("running");print(cmd,flush=True)
    save("failed","timeout "+str(plan["actions"][len(rows):]))
if __name__=="__main__":run(Path(sys.argv[1]))
