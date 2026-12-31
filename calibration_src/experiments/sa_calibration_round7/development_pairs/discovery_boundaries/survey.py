from collections import Counter
from .classify import SOURCE,HERE,campaign

def run():
    manifest=campaign.read(SOURCE/'manifest.json')
    parent=campaign.read(campaign.RUNS/manifest['source']/'manifest.json')
    assert parent['purpose']!='acceptance'
    # The source recheck is ongoing. Pin all available completed rows up to this known observed index.
    rows={int(p.stem):campaign.read(p) for p in SOURCE.glob('[0-9]*.json') if int(p.stem)<=2069}
    groups=Counter();sub=Counter();camp=[]
    for index,row in rows.items():
        before=row['after'].get('first_partial')
        if before:
            after=before['after'];tag=after['page']+'/'+','.join(after['gaps']);groups[tag]+=1
            if after['page']=='GRID_UNVERIFIED':
                pre=before['before'];sub[(pre['scene'],str(pre.get('event')))]+=1
                if '/REST/' in pre['scene']:camp.append(index)
    assert {604,1053,1263}<=set(camp)
    campaign.write(HERE/'SURVEY.json',dict(development_source=manifest['source'],source_manifest=campaign.sha(SOURCE/'manifest.json'),
                  source_version=manifest['edition'],completed_indices=sorted(rows),sampled=len(rows),first_incomplete=groups.most_common(),
                  first_grid_origins=[[*pair,n] for pair,n in sub.most_common()],camp=sorted(camp)))
if __name__=='__main__':run()
