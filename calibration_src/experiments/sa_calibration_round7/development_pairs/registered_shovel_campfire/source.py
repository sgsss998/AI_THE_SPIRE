"""Restore the registered campfire before pressing Dig, with relic pools and all reward-generation streams."""
import gzip,json
from pathlib import Path
from ..registered_elite_generation import source as elite
from ..registered_boss_bell_gifts import source as bell
from ..registered_family_reward_origins import survey
HERE=Path(__file__).resolve().parent
CASES=(6638,)
files=elite.files
def run():
    i,=CASES;a=files.read(elite.OLD/"AUDIT_367.json");root=elite.OLD/"cohort"/a["signature"]/a["runner"]
    row=next(z for z in files.read(root/"RESULT_0_of_1.json")["rows"] if z["index"]==i)
    path=root/"routes"/f"{i:04}.json.gz";assert files.sha(path)==row["record"]
    r=json.loads(gzip.decompress(path.read_bytes()));job=r["identity"]["job"];seq=r["row"]["actions"]
    old=files.read(survey.HERE/"cases"/f"{i}.json");e,s,f=elite.loot.replay(elite.edition,job,seq[:-1])
    assert e._raw.packet_sha256==old["source"];before=bell.earlier.snap(e,f);before["map_xy"]=list(map(int,e._raw.raw_base[10:12]));rng=elite.reader().read(e._source._env,False)
    f=elite.loot.step(s,f,seq[-1]);assert e._raw.packet_sha256==old["after_source"] and f.page=="REWARD_UNVERIFIED"
    after=bell.earlier.snap(e,f);end=elite.reader().read(e._source._env,False)
    files.write(HERE/f"INPUT_{i}.json",dict(index=i,job=job,inputs=seq,old_route=files.sha(path),old_signature=a["signature"],
               before=before,after=after,streams=rng,end=end,physical=old["physical"]))
    print(i,before["held"],after["offers"],before["rng"],after["rng"],flush=True)
if __name__=="__main__":run()
