"""Compare original boss choices, curse, gift object locations, potion rights, upgrades and act-two arrival."""
import sys
from . import candidate,session
from ...linked_loot import bottle

EXCLUDED={"Bottled Flame","Bottled Lightning","Bottled Tornado","Whetstone"}
from .source import HERE,files,earlier,elite

def run(i,plan):
    path=HERE/f"ORIGINAL_{i}_{plan}.json";original=files.read(path);data=files.read(HERE/f"INPUT_{i}.json")
    e,s,f=elite.loot.replay(candidate,data["job"],data["inputs"][:-1])
    first_reward=next(r for r in original["rows"] if r["screen"]=="COMBAT_REWARD" and len(r["shelf"])==3)
    checks=[]
    def check(label,want,got):checks.append(dict(label=label,original=want,observed=got,equal=want==got))
    for n,row in enumerate(original["rows"]):
        snap=earlier.snap(e,f);v=f.state.vector;tag=row.get("label");screen=row["screen"]
        expected_page="BOSS_BELL_LEAVE_WARNING" if row.get("tip") else {"BOSS_REWARD":"BOSS_RELIC_PICKER","GRID":session.prior.old.PREVIEW,
                       "COMBAT_REWARD":"COMBAT_REWARD","MAP":f.page}.get(screen,screen)
        check("page",expected_page,f.page)
        if expected_page!=f.page:break
        check("health, coins, floor, act",[*row["stats"],row["floor"],row["act"]],list(v[:5]))
        check("keys",row["keys"],[bool(w) for w in v[12:15]])
        check("relic order and counters",[x[:2] for x in row["owned"]],snap["held"])
        check("deck positions and upgrades",[x[:2] for x in row["deck"]],snap["deck"])
        check("potion identities",[x[0] for x in row["belt"]],snap["belt"])
        physical=[j for j,c in enumerate(bottle.observer().deck(e._source._env)) if c[3]]
        check("bottled skill identity at physical deck slot",row["bottled"],physical)
        if screen=="GRID":
            check("original leaves pools intact pending curse confirmation",data["boss"]["pools"],row["pools"])
            next_shelf=[earlier.paired.native_relic(x[1]) for x in data["after_bell"]["offers"] if x[0]==2]
            after=dict(row["pools"])
            for tier,gift in zip(("common","uncommon","rare"),next_shelf):
                remaining=list(after[tier])
                while remaining and remaining[0] in EXCLUDED:remaining.pop(0)
                check("first eligible "+tier+" gift",gift,remaining.pop(0))
                after[tier]=remaining
            check("retail post-confirmation ordered pools",first_reward["pools"],after)
            check("simulator reserves the same original draws and exclusions",first_reward["pools"],snap["pools"])
        else:
            check("ordered relic pools",row["pools"],snap["pools"])
        if screen!="MAP":
            check("upgrade stream",list(map(int,row["misc"])),list(session.misc(e._source._env)))
        if screen=="MAP":
            check("act two map",True,v[4]==2 and v[6]==5)
            break
        powers=[]
        for j,p in enumerate(row["belt"]):
            if p[2] and ("potion" in row["rights"]):powers.append(105+j)
            if p[1] and ("potion" in row["rights"]):powers.append(70+j)
        if screen=="BOSS_REWARD":
            names=[earlier.paired.native_relic(x[1]) for x in snap["offers"] if x[0]==2]
            check("ordered boss offerings",[x[0] for x in row["shelf"]],names)
            actions={110,111,112,177,*powers}
        elif row.get("tip"):
            actions={172}
        elif screen=="GRID":
            check("actual curse name",["CurseOfTheBell"],[x[0] for x in row["grid"]]);check("encoded curse",True,v[322:324]==(1,session.prior.old.gifts.CURSE))
            actions={172,*powers}
        else:
            actual=[earlier.paired.native_relic(int(v[j+1])) for j in range(322,706,6) if v[j]==2]
            check("ordered Bell gifts",[x[0] for x in row["shelf"]],actual)
            actions={171,*range(110,110+len(row["shelf"])),*powers}
        check("complete legal actions",sorted(actions),earlier.legal(f))
        check("no action gaps",[],list(f.action_gaps))
        if tag=="bell" or (tag and tag.startswith("take ")):action=110+int(row["cmd"].split()[1])
        elif tag=="discard potion":action=105
        elif tag in ("curse","dismiss warning"):action=172
        elif tag in ("leave gifts","first leave"):action=171
        else:raise ValueError(tag)
        check("enabled "+str(action),True,bool(f.supported_actions[action]))
        if not f.supported_actions[action]:break
        f=elite.loot.step(s,f,action)
    first=next((r for r in checks if not r["equal"]),None)
    result=dict(index=i,plan=plan,input=files.sha(path),signature=candidate.interface_signature().state_sha256,
                matched=first is None and n==len(original["rows"])-1,first=first,checks=checks)
    files.write(HERE/f"PAIRED_{i}_{plan}.json",result);print(i,plan,result["matched"],first,flush=True)
if __name__=="__main__":
    for i in map(int,sys.argv[1:]):
        for branch in ("all","skip"):run(i,branch)
