"""Find later physical decisions in a completed rerun, preserving their distinct original coordinates."""
from pathlib import Path
import gzip,json,sys
from . import source,edition

def run(i):
    files=sorted((source.HERE/'replays').glob(f'*/NATURAL_{i}.json'),key=lambda p:p.stat().st_mtime)
    data=source.files.read(files[-1]);item=data['first_partial']
    if not item:return
    route=files[-1].with_name(f'ROUTE_{i}.json.gz')
    row=json.loads(gzip.decompress(route.read_bytes()));t=item['step'];actions=row['actions'][:t]
    e,s,f=source.hand.replay(edition,data['job'],actions[:-1])
    before=source.snapshot(e,f);a=actions[-1];f=source.hand.step(s,f,a);after=source.snapshot(e,f)
    out=dict(index=i,job=data['job'],step=t,action=a,source_route=source.files.sha(route),prefix=actions,before=before,after=after,
        menu=dict(task=e._raw.choice_metadata['selection']['task_name'],page=f.page,belt=[source.POTIONS.get(w) for w in f.state.vector[17:19]],
                  floor=int(f.state.vector[3]),gaps=f.action_gaps,legal=source.hand.legal(f),relics=after['relics']))
    source.files.write(source.HERE/f'LATER_{i}_{t}.json',out);print(i,t,out['menu'],flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]:run(int(a))
