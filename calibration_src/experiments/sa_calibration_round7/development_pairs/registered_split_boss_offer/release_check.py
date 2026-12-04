"""Verify the exported four-way Slime Boss Power Potion evidence without running the game."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def verify():
    manifest=read(ROOT/'FILES.json');summary=read(ROOT/'RESULT.json');assert sha(ROOT/'FILES.json')==summary['manifest'] and manifest['signature']==summary['signature']
    for key,parent in [('runtime',ROOT.parent.parent),('calibration',ROOT),('retail',ROOT),('results',ROOT)]:
        for path,digest in manifest[key].items():assert sha(parent/path)==digest
    paired=read(ROOT/'PAIRED.json');branches=read(ROOT/'BRANCHES.json')
    assert paired['signature']==branches['signature']==manifest['signature'];assert len(paired['tested'])==len(branches['registered'])==4
    assert [z['action'] for z in branches['registered']]==[110,111,112,177]
    for z in paired['tested']:
        p=ROOT/f"RETAIL_SPLIT_{z['choice']}.json";r=read(p);assert sha(p)==z['native'] and r['source']==manifest['source_game'] and r['status']=='settled'
        assert len(z['rows'])==len(r['rows'])==3 and r['original_sha']==paired['origin']==manifest['source_journal']
    assert len(branches['negative'])==7
    route=read(ROOT/'ROUTE_18.json');assert route['confirmed_original_inputs_through']==286 and route['original']==manifest['source_journal']
    capture=read(ROOT/'ROUTE_CHECKPOINT.json');assert capture['full_replay_sha']==manifest['full_route'] and capture['replayed']==capture['original']==290
    assert capture['decision']['public_action']==110 and capture['decision']['offered']==[110,111,112,177]
    print('4 real choices, 12 paired states, 7 rejected controls')
if __name__=='__main__':verify()
