"""Restore the latest two Bell games before the boss chest's constructor draws its inventory."""
from pathlib import Path
import gzip,json
from ..registered_elite_generation import source as elite
from ..registered_boss_relic_offers import source as earlier
from ..registered_family_reward_origins import survey
HERE=Path(__file__).resolve().parent
CASES=(6102,6546)
files=elite.files
def run(i):
    a=files.read(elite.OLD/"AUDIT_367.json");folder=elite.OLD/"cohort"/a["signature"]/a["runner"]
    entry=next(x for x in files.read(folder/"RESULT_0_of_1.json")["rows"] if x["index"]==i)
    p=folder/"routes"/f"{i:04}.json.gz";assert files.sha(p)==entry["record"]
    r=json.loads(gzip.decompress(p.read_bytes()));job=r["identity"]["job"];seq=r["row"]["actions"]
    old=files.read(survey.HERE/"cases"/f"{i:04}.json")
    e,s,f=elite.loot.replay(elite.edition,job,seq[:-32])
    opening=boss=None
    for move in seq[-32:]:
        if f.page=="COMBAT_REWARD" and f.state.vector[3]==16 and move==171:
            opening=earlier.snap(e,f)
            opening["misc"]=elite.reader().read(e._source._env,False)["misc"]
        if f.page=="BOSS_RELIC_PICKER" and e._raw.packet_sha256==old["source"]:
            boss=earlier.snap(e,f)
        f=elite.loot.step(s,f,move)
    assert opening and boss and f.page=="REWARD_UNVERIFIED" and e._raw.packet_sha256==old["after_source"]
    after=earlier.snap(e,f)
    files.write(HERE/f"INPUT_{i}.json",dict(index=i,job=job,inputs=seq,old_signature=a["signature"],old_route=files.sha(p),
                                          opening=opening,boss=boss,after_bell=after))
    print(i,[earlier.paired.native_relic(row[1]) for row in boss["offers"] if row[0]==2],
          [earlier.paired.native_relic(row[1]) for row in after["offers"] if row[0]==2],boss["belt"],flush=True)
if __name__=="__main__":
    for i in CASES:run(i)
