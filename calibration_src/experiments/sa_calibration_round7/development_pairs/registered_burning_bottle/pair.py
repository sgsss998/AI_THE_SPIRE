"""Compare the actual key and bottled physical card through both orders of permanent pickups."""
import sys
from . import candidate
from .source import HERE,files,elite
from ...linked_loot import bottle

def run(branch):
    path=HERE/f"ORIGINAL_6170_{branch}.json"
    reference=files.read(path)
    data=files.read(HERE/"INPUT_6170.json")
    e,s,f=elite.loot.replay(candidate,data["job"],data["inputs"][:-1])
    f=elite.loot.step(s,f,data["inputs"][-1])
    names=e._source._backend.CARD_IDS
    ids=elite.chest.core_pools()[0]
    checks=[]
    def compare(label,original,observed):
        checks.append(dict(label=label,original=original,observed=observed,equal=original==observed))
    for key,value in data["post_streams"].items():
        source=reference["generated"][key]
        compare(key,list(map(int,source)) if isinstance(value,list) else source,value)
    for n,row in enumerate(reference["rows"]):
        v=f.state.vector
        page="ELITE_BOTTLE_POWER" if row["screen"]=="GRID" else row["screen"]
        compare("page",page,f.page)
        if page!=f.page:break
        compare("hp, max HP, gold, floor",[row[k] for k in ("hp","max_hp","gold","floor")],list(v[:4]))
        compare("keys",row["keys"],[bool(x) for x in v[12:15]])
        compare("relics",row["relics"],[[ids[elite.chest.REL[k]],c-1] for k,c in elite.chest.relics(v)])
        compare("physical card identities and ranks",[c[:2] for c in row["deck"]],[[names[k-1],u] for k,u in elite.chest.deck(v)])
        compare("belt",[p[0] for p in row["belt"]],[elite.chest.POTIONS.get(k,"Potion Slot") for k in v[17:17+int(v[16])]])
        physical=[[j,names[k-1],u] for j,(k,u,m,b) in enumerate(bottle.observer().deck(e._source._env)) if b]
        compare("physical bottled power",row["bottled"],physical)
        if physical:
            compare("encoded bottled power position",physical[0][0]+1,int(v[3117]))
        if page=="ELITE_BOTTLE_POWER":
            uuids=[c[-1] for c in row["deck"]]
            original=[[uuids.index(u),name,rank] for name,rank,u in row["offered"]]
            slots=e._source._elite_bottle_slots
            observed=[[j,names[int(v[323+6*k])-1],int(v[324+6*k])] for k,(j,i) in enumerate(slots)]
            compare("offered powers with permanent positions",original,observed)
        elif page=="COMBAT_REWARD":
            observed=[]
            for j in range(322,706,6):
                k,x,u,g,seen,on=v[j:j+6]
                if not k or seen:continue
                if k==2:observed.append(["RELIC",ids[elite.chest.REL[int(x)]]])
                if k==3:observed.append(["POTION",elite.chest.POTIONS[int(x)]])
                if k==4:observed.append(["GOLD",int(x)])
                if k==5:observed.append(["EMERALD_KEY"])
                if k==15:observed.append(["CARD"])
            original=[]
            for item in row["rewards"]:
                tag=item["reward_type"]
                detail=[item["relic"]["id"]] if tag=="RELIC" else [item["potion"]["id"]] if tag=="POTION" else [item["gold"]] if tag=="GOLD" else []
                original.append([tag,*detail])
            compare("reward menu",original,observed)
        else:
            compare("ordered card reward",[c[:2] for c in row["cards"]],[[names[int(v[j+1])-1],int(v[j+2])] for j in range(322,706,6) if v[j]==1])
        if n==len(reference["rows"])-1:break
        cmd=row["cmd"]
        action=177 if cmd=="skip" else 110+int(cmd.split()[1])
        compare("enabled action "+str(action),True,bool(f.supported_actions[action]))
        if not f.supported_actions[action]:break
        f=elite.loot.step(s,f,action)
    first=next((c for c in checks if not c["equal"]),None)
    result=dict(signature=candidate.interface_signature().state_sha256,input=files.sha(path),first=first,
                matched=first is None and n==len(reference["rows"])-1,checks=checks)
    files.write(HERE/f"PAIRED_6170_{branch}.json",result)
    print(branch,result["matched"],first,flush=True)
if __name__=="__main__":
    for branch in sys.argv[1:]:run(branch)
