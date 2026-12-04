"""Follow the original Dig, pickup or refusal, and verify geographic continuations as well as the item."""
import sys
from . import candidate
from .source import HERE,files,elite,bell
def run(branch):
    inp=files.read(HERE/"INPUT_6638.json");p=HERE/f"ORIGINAL_6638_{branch}.json";orig=files.read(p)
    e,s,f=elite.loot.replay(candidate,inp["job"],inp["inputs"][:-1]);checks=[]
    def compare(k,a,b):checks.append(dict(label=k,original=a,observed=b,equal=a==b))
    for n,row in enumerate(orig["rows"]):
        snap=bell.earlier.snap(e,f);v=f.state.vector;screen=row["screen"]
        if screen=="REST":compare("rest room",True,v[6:10]==(7,0,2,0))
        if screen=="COMBAT_REWARD":compare("reward page",screen,f.page)
        if screen=="MAP":compare("map",True,v[6]==5)
        compare("current HP, max HP, gold, floor",[row[k] for k in ("hp","max_hp","gold","floor")],list(v[:4]))
        compare("deck with upgrades",[c[:2] for c in row["deck"]],snap["deck"])
        compare("relic order and counters",[r[:2] for r in row["held"]],snap["held"])
        compare("keys",row["keys"],list(map(bool,v[12:15])))
        compare("potion belt",[p[0] for p in row["belt"]],snap["belt"])
        compare("ordered relic pools",row["pools"],snap["pools"])
        compare("relic random stream",list(map(int,row["rng"])),list(snap["rng"]))
        if screen=="MAP":
            next_cols=sorted(int(v[j+1]) for j in range(322,706,6) if v[j]==7 and v[j+5])
            compare("next reachable map columns",[int(x.split("=")[1]) for x in row["options"]],next_cols)
            break
        if screen=="REST":
            binds=sorted((b.policy_id,b.simulator_id) for b in e._raw.bindings if b.operation=="choose_rest_option")
            compare("available campfire options",row["options"],[{82:"smith",83:"recall",86:"dig"}.get(k) for j,k in binds])
            rights={a for a,k in binds};move=110+int(row["cmd"].split()[1])
        else:
            observed=[bell.earlier.paired.native_relic(int(v[j+1])) for j in range(322,706,6) if v[j]==2 and v[j+5]]
            compare("dug-up item",[x[0] for x in row["shelf"]],observed)
            rights={171,*range(110,110+len(observed))}
            move=171 if row["cmd"]=="proceed" else 110+int(row["cmd"].split()[1])
        compare("available actions",sorted(rights),bell.earlier.legal(f));compare("no unavailable controls",[],list(f.action_gaps))
        compare("executed "+str(move),True,bool(f.supported_actions[move]))
        if not f.supported_actions[move]:break
        f=elite.loot.step(s,f,move)
    first=next((r for r in checks if not r["equal"]),None)
    files.write(HERE/f"PAIRED_6638_{branch}.json",dict(index=6638,signature=candidate.interface_signature().state_sha256,input=files.sha(p),
          matched=first is None and n==len(orig["rows"])-1,first=first,checks=checks))
    print(branch,first,flush=True)
if __name__=="__main__":
    for b in sys.argv[1:]:run(b)
