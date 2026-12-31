"""Recover the real boss chest inventory and reward-generation randomness before picking Sozu's Tiny House."""
from pathlib import Path
import gzip,json
from ..registered_boss_bell_gifts import source as shared
from ..registered_elite_generation import source as elite
from ..registered_family_reward_origins import survey
HERE=Path(__file__).resolve().parent
CASES=(5192,)
files=elite.files
def run():
    i,=CASES;a=files.read(elite.OLD/"AUDIT_367.json");base=elite.OLD/"cohort"/a["signature"]/a["runner"]
    entry=next(x for x in files.read(base/"RESULT_0_of_1.json")["rows"] if x["index"]==i)
    path=base/"routes"/f"{i:04}.json.gz";assert files.sha(path)==entry["record"]
    route=json.loads(gzip.decompress(path.read_bytes()));job=route["identity"]["job"];seq=route["row"]["actions"]
    old=files.read(survey.HERE/"cases"/f"{i}.json");e,s,f=elite.loot.replay(elite.edition,job,seq[:-32]);opening=boss=None
    for aid in seq[-32:]:
        if f.page=="COMBAT_REWARD" and f.state.vector[3]==16 and aid==171:opening=shared.earlier.snap(e,f)
        if f.page=="BOSS_RELIC_PICKER" and e._raw.packet_sha256==old["source"]:
            boss=shared.earlier.snap(e,f);streams=elite.reader().read(e._source._env,False)
        f=elite.loot.step(s,f,aid)
    assert opening and boss and e._raw.packet_sha256==old['after_source'] and f.page=="REWARD_UNVERIFIED"
    after=shared.earlier.snap(e,f);end=elite.reader().read(e._source._env,False)
    data=dict(index=i,job=job,inputs=seq,old_route=files.sha(path),old_signature=a["signature"],opening=opening,boss=boss,after=after,streams=streams,end=end)
    files.write(HERE/f"INPUT_{i}.json",data);print(i,boss["belt"],[x for x in after["offers"]],flush=True)
if __name__=="__main__":run()
