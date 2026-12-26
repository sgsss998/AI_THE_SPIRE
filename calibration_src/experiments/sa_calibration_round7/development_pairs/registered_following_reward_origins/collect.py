"""Capture unresolved reward inputs from an exact registered edition and keep the physical source identity."""
import gzip,importlib,json,sys
from pathlib import Path
from ..registered_elite_generation import source as elite
from ..registered_boss_bell_gifts import source as bell
from ..registered_adventurer_rewards import source as ev
from ..registered_looter_bowl import capture as loot
from ..registered_louse_choke.session import battle
from ..registered_family_reward_origins import survey as old
from ...linked_loot import bottle
HERE=Path(__file__).resolve().parent
files=elite.files

def collect(name,i):
    signed=importlib.import_module("experiments.sa_calibration_round7.development_pairs."+name+".edition")
    signature=signed.interface_signature().state_sha256
    path,=(HERE.parent/name/"cohort"/signature).glob(f"*/routes/{i:04}.json.gz")
    r=json.loads(gzip.decompress(path.read_bytes()));job=r["identity"]["job"];moves=r["row"]["actions"]
    e,s,f=loot.replay(signed,job,moves[:-1]);before=e._raw;env=e._source._env
    post=r["row"]["stop"];assert post["before"]["page"]==f.page
    pre=bell.earlier.snap(e,f);pre["map_xy"]=list(map(int,before.raw_base[10:12]));in_battle=before.raw_base[6]==9
    pre["streams"]=elite.reader().read(env,in_battle)
    pre["bottles"]=[j for j,c in enumerate(bottle.observer().deck(env)) if c[3]]
    if in_battle:
        pre["actors"]=battle.r3.ordinary.observer().inspect(env)
        pre["map_and_burning_xy"]=elite.mapping().position(env)
    next_f=loot.step(s,f,moves[-1]);after=bell.earlier.snap(e,next_f)
    assert next_f.page==post["after"]["page"]=="REWARD_UNVERIFIED"
    after["streams"]=elite.reader().read(env,False);after["actors"]=battle.r3.ordinary.observer().inspect(env)["rows"] if in_battle else []
    prior=old.HERE/"cases"/f"{i:04}.json"
    reused=prior.is_file() and files.read(prior)["after_source"]==e._raw.packet_sha256
    result=dict(index=i,job=job,source_edition=name,signature=signature,registered_source_sha256=files.sha(path),route_actions=moves,
        same_physical_as_old47=reused,entry=pre,after=after,action=moves[-1],undecided=native_rights(e))
    files.write(HERE/f"{name}_{i:04}.json",result)
    names=bell.earlier.paired.native_relic
    print(name,i,len(moves),pre["stats"][3],pre["held"],"enemy",[(x["id"],x["hp"]) for x in pre.get("actors",{}).get("rows",[])],
          "all",[(int(x[0]), names(x[1]) if x[0]==2 else x[1]) for x in after["offers"]],"old same",reused,flush=True)
def native_rights(e):
    return [dict(kind=x["kind_name"],parameters=x["parameters"],legal=x["legal"]) for x in e._raw.choice_metadata["choices"]]
if __name__=="__main__":
    for i in map(int,sys.argv[2:]):collect(sys.argv[1],i)
