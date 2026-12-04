from tempfile import TemporaryDirectory
from pathlib import Path
import json,sys
from .source import HERE,io
from ..registered_ectoplasm_rewards.original import java as parasite
from ..registered_bowl_following.retail import replace
from ..registered_looter_bowl import original as live

PATHS={'drink':['ordinary','card','take2','potion','drink0','leave'],
       'discard':['ordinary','card','take2','potion','drop0','leave'],
       'carry':['ordinary','card','take2','potion','leave']}


def java():
    s=replace(parasite(),'monsterList.add("Shell Parasite")','monsterList.add("Snake Plant")')
    return replace(s,'instanceof com.megacrit.cardcrawl.monsters.city.ShelledParasite','instanceof com.megacrit.cardcrawl.monsters.city.SnakePlant')


def peer():
    return replace(live.controls(),"            elif label.startswith('drop'):","            elif label=='drink0':cmd='potion use 0'\n            elif label.startswith('drop'):")


def run(tag):
    dest=HERE/('ORIGINAL_'+tag+'.json')
    if dest.exists():raise FileExistsError(dest)
    c=io.read(HERE/'CASE.json');gen=io.read(HERE/'GENERATION.json');before=c['before']
    assert gen['root_action']==353 and before['stats'][22]==gen['stats'][22]+1
    assert gen['registered_interactions'][2]['choice']==['card',2]
    cfg=dict(seed=str(c['job']['seed']),stats=gen['stats'],streams=gen['words'],held=before['held'],belt=[None,None],
             deck=before['deck'][:-1],choices=PATHS[tag])
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);src=folder/'ReturnedPurse.java';inp=folder/'peer.py';src.write_text(java());inp.write_text(peer())
        r=live.run(c['job']['seed'],'actual-fruit-reward-'+tag,[src],inp,prepare)
        r.update(native_game=r['source'],source=io.sha(HERE/'GENERATION.json'),java=io.sha(src),peer=io.sha(inp))
    r.update(config=cfg,plan=PATHS[tag]);io.write(dest,r);print(tag,r['rows'][-1]['hp'],r['rows'][-1]['max_hp'],flush=True)


if __name__=='__main__':
    for tag in sys.argv[1:] or PATHS:run(tag)
