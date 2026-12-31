"""Compare the native boss relic, gift, skipped or kept card and act-two entry using public inputs."""
import sys
from .source import HERE,files,elite,shared
from . import candidate
def run(branch):
    data=files.read(HERE/"INPUT_5192.json");p=HERE/f"ORIGINAL_5192_{branch}.json";real=files.read(p)
    e,s,f=elite.loot.replay(candidate,data["job"],data["inputs"][:-1]);checks=[];names=e._source._backend.CARD_IDS
    def check(label,want,got):checks.append(dict(label=label,original=want,observed=got,equal=want==got))
    for n,r in enumerate(real["rows"]):
        v=f.state.vector;snap=shared.earlier.snap(e,f);page=r["screen"]
        check("screen",page,{"BOSS_RELIC_PICKER":"BOSS_REWARD"}.get(f.page,"MAP" if f.state.vector[6]==5 else f.page))
        check("health gold floor act",[r[k] for k in ("hp","max_hp","gold","floor","act")],list(v[:5]))
        check("deck and upgrade ranks",[c[:2] for c in r["deck"]],snap["deck"]);check("relics and counters",r["relics"],snap["held"])
        check("potions",[x[0] for x in r["belt"]],snap["belt"]);check("keys",r["keys"],list(map(bool,v[12:15])))
        if page=="MAP":break
        streams=elite.reader().read(e._source._env,False)
        for name,value in r["streams"].items():check(name,list(map(int,value)) if isinstance(value,list) else value,list(streams[name]) if isinstance(value,list) else streams[name])
        if page=="BOSS_REWARD":
            ids=[shared.earlier.paired.native_relic(q[1]) for q in snap["offers"] if q[0]==2]
            check("boss chest offerings",r["shelf"],ids);actions={110,111,112,177}
        elif page=="COMBAT_REWARD":
            offers=[];actual=[]
            for a in r["rewards"]:
                tag=a["reward_type"];offers.append([tag]+([a["gold"]] if tag=="GOLD" else [a["potion"]["id"]] if tag=="POTION" else []))
            for j in range(322,706,6):
                k,x,_,_,seen,_=v[j:j+6]
                if not k or seen:continue
                if k==4:actual.append(["GOLD",int(x)])
                if k==3:actual.append(["POTION",elite.chest.POTIONS[int(x)]])
                if k==15:actual.append(["CARD"])
            check("reward menu",offers,actual);actions={171,*range(110,110+len(offers))}
        else:
            check("card choice",r["cards"],[[names[int(v[j+1])-1],int(v[j+2])] for j in range(322,706,6) if v[j]==1]);actions={177,*range(110,110+len(r["cards"]))}
        check("complete legal actions",sorted(actions),shared.earlier.legal(f))
        check("public action gaps",[],list(f.action_gaps))
        cmd=r["cmd"];act=171 if cmd=="proceed" else 177 if cmd=="skip" else 110+int(cmd.split()[1])
        check("action "+str(act),True,bool(f.supported_actions[act]))
        if not f.supported_actions[act]:break
        f=elite.loot.step(s,f,act)
    first=next((x for x in checks if not x["equal"]),None)
    files.write(HERE/f"PAIRED_5192_{branch}.json",dict(signature=candidate.interface_signature().state_sha256,input=files.sha(p),
             matched=first is None and n==len(real["rows"])-1,first=first,checks=checks))
    print(branch,first,flush=True)
if __name__=="__main__":
    for branch in sys.argv[1:]:run(branch)
