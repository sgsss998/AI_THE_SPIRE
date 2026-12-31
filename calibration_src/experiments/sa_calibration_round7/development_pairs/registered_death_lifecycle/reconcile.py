"""Join old and new registrations by job and exact action prefix, retaining changed routes separately."""
from collections import Counter
from . import capture,survey
import gzip,json
def run(final=True):
    source=survey.campaign.read(survey.HERE/'SOURCE_52.json')
    files={int(p.name[:4]):p for p in (survey.NEW/'cohort').rglob('routes/*.json.gz')};items=[]
    for c in source['cases']:
        pos=c['index']
        if pos not in files:continue
        before=capture.recover(c);path=files[pos];d=json.loads(gzip.decompress(path.read_bytes()));r=d['row']
        assert d['identity']['job']==c['job']
        after=r['actions'];idx=next((j+1 for j,(a,b) in enumerate(zip(before,after)) if a!=b),None)
        if idx:change='different_path'
        elif len(after)<len(before):change='stopped_earlier'
        elif len(after)>len(before):change='continued_past_same_inputs'
        elif r['cause']==[survey.GAP]:change='same_death_stop'
        else:change='other_stop_same_inputs'
        old,new=[c[k]['actors'] for k in ('old','new')]
        same=[(a['slot'],a['id']) for a in old]==[(a['slot'],a['id']) for a in new]
        prev=[a['slot'] for a in old if a['hp']<=0];post=[a['slot'] for a in new if a['hp']<=0]
        kind='memory_return' if c['before_page']=='LIQUID_MEMORIES_DISCARD' else 'roster_replaced' if not same else 'standing_corpse' if prev==post else 'new_casualty_same_roster'
        items.append(dict(index=pos,kind=kind,horn='GREMLIN_HORN' in c['old']['held'],old=len(before),new=len(after),change=change,first_different_input=idx,
                          old_route=c['route'],new_route=survey.campaign.sha(path),new_first_partial=r['first_partial']['step'] if r['first_partial'] else None,new_stop=r['cause']))
    counts=Counter(r['change'] for r in items)
    print(len(files),len(items),counts)
    if final:
        assert len(files)==367 and len(items)==52
        survey.campaign.write(survey.HERE/'RECONCILED_52.json',dict(old=source['signature'],new=d['identity']['signature'],counts=counts,cases=items))
if __name__=='__main__':
    import sys
    run('--partial' not in sys.argv)
