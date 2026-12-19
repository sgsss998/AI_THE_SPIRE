import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/"plan").read_bytes());buffer=b"";started=False;rows=[];last={};poll=0;deadline=time.monotonic()+100
    ready=selectors.DefaultSelector();ready.register(sys.stdin,selectors.EVENT_READ)
    def save(status,error=None):
        p=root/"result.tmp";p.write_text(json.dumps(dict(status=status,error=error,rows=rows,last=last)));p.replace(root/"result")
    print("ready",flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>poll:print("state",flush=True);poll=time.monotonic()+1
        if not ready.select(.2):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b"\n" in buffer:
            line,_,buffer=buffer.partition(b"\n")
            try:r=json.loads(line)
            except ValueError:continue
            if r.get("error"):return save("failed",r["error"])
            if not r.get("ready_for_command"):continue
            rights=r["available_commands"]
            if not r.get("in_game"):
                if not started and 'start' in rights:
                    print("start THE_SILENT 20 "+cfg["display"],flush=True);started=True
                continue
            if not (root/"objects").is_file():continue
            g=r["game_state"];s=g["screen_type"];ss=g["screen_state"];obj=json.loads((root/"objects").read_bytes())
            if g["floor"]!=int(cfg["stats"][3]) or g["act"]!=obj["act"]:continue
            if s=="COMBAT_REWARD" and obj["screen"]!=s:continue
            opts=g.get("choice_list",[]);rewards=ss.get("rewards",[])
            if s=="COMBAT_REWARD" and [u["relic"]["id"] for u in rewards if u["reward_type"]=="RELIC"]!=[x[0] for x in obj["shelf"]]:continue
            now=dict(screen=s,options=opts,rewards=rewards,rights=rights,hp=g["current_hp"],max_hp=g["max_hp"],gold=g["gold"],floor=g["floor"],
                     deck=[[c["id"],c["upgrades"],c["uuid"]] for c in g["deck"]],held=obj["owned"],shelf=obj["shelf"],keys=obj["keys"],pools=obj["pools"],
                     belt=[[p["id"],p["can_use"],p["can_discard"]] for p in g["potions"]],rng=obj["relic_rng"])
            if now==last:continue
            last=now;save("running")
            if not rows:
                if s!="REST" or "dig" not in opts:continue
                cmd="choose "+str(opts.index("dig"));label="dig"
            elif s=="COMBAT_REWARD" and rows[-1].get("label")=="dig":
                if len(rewards)!=1 or rewards[0]["reward_type"]!="RELIC":continue
                cmd="choose 0" if cfg["which"]=="take" else "proceed";label=cfg["which"]
            elif s=="COMBAT_REWARD" and rows[-1].get("label")=="take":
                if rewards:continue
                cmd="proceed";label="leave"
            elif s=="REST" and "proceed" in rights and rows[-1].get("label") in ("skip","leave"):
                cmd="proceed";label="leave room"
            elif s=="MAP":
                rows.append(now);return save("settled")
            else:continue
            if cmd.split()[0] not in rights:continue
            rows.append(dict(now,label=label,cmd=cmd));save("running");print(cmd,flush=True)
    save("failed","no next command")
if __name__=="__main__":run(Path(sys.argv[1]))
