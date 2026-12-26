import json
from ..event_deck_selection import live
from . import source
ORDER=[0,6,19,1,2,3,4,5,7,8,9,10,11,12,13,14,15,16,17,18]
def plan(i):
    if i==-1:return ['rest','leave']
    extras={0:['reject-skip','reject-cancel','use0','drop0'],19:['use1','drop1'],6:['reject-proceed','reject-confirm','reject-choose 20']}
    return ['read',*extras.get(i,[]),'pick'+str(i),'leave']
def run(i):
    case=source.campaign.read(source.HERE/'SOURCE.json');cfg={k:case[k] for k in ('stats','keys','deck','belt')}
    cfg.update(held=case['classes'],seed=str(case['job']['seed']),rng=[str(v) for v in case['initial']],script=plan(i))
    path=source.HERE/f'RETAIL_{i}.json';src=source.HERE/'LibraryPosition.java';peer=source.HERE/'peer.py'
    if path.exists():
        out=source.campaign.read(path);assert out['peer']==source.campaign.sha(peer) and out['fixture_sources'][src.name]==source.campaign.sha(src);return
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.library='+str(root/'plan')]
    out=live.run(case['job']['seed'],'library-egg-'+str(i),[src],peer,prepare)
    out.update(plan=cfg['script'],peer=source.campaign.sha(peer),case=source.campaign.sha(source.HERE/'SOURCE.json'))
    source.campaign.write(path,out);print(i,len(out['rows']),out['rows'][0]['options'],out['rows'][-1]['stats'],flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else [*ORDER,-1]:run(i)
