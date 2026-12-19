from . import survey as superv
from experiments.sa_calibration_round7.death_family.verify import step,deep
from experiments.sa_calibration_round7.death_family import session as ordinary

def first_kills(r):
    e=superv.baseline.make_engine();s=superv.baseline.make_session(e);f=s.reset(r['seed']);events=[]
    final_floor=r['engine_floor'];records=[]
    for k,aid in enumerate(r['actions']):
        a=e._source._current.raw_base
        g=step(s,f,aid);v=e._source._current.raw_base
        if v[3]==final_floor and v[7] and a[3:6]==v[3:6] and a[7]:
            m=ordinary.r3.ordinary.observer().inspect(e._source._env)
            for j,w in enumerate(m['rows']):
                i=993+52*j
                if w['hp']==0 and a[i]==v[i] and a[i+1]>0:
                    events.append(dict(k=k,aid=aid,card=e._source._backend.CARD_IDS[int(a[1253+6*(aid%10)])-1] if aid<60 else None,
                       pot=a[17:19],player_before=a[898:993],player_after=v[898:993],actors_before=[a[i:i+52] for i in range(993,1253,52) if a[i]],
                       dead=j,id=w['id'],before=a[i:i+52],after=v[i:i+52],living=[(r['id'],r['hp'],r['block'],r['powers']) for r in m['rows']],post=deep.allowed(g)))
            if k>=len(r['actions'])-4:records.append(dict(k=k,aid=aid,task=e._source._current.choice_metadata['selection']['task_name'],w=m))
        f=g
    return dict(seed=r['seed'],events=events,tail=records)

if __name__=='__main__':
    data=[first_kills(r) for r in superv.rows()];superv.survey.write(superv.HERE/'LINEAGE.json',data)
    print([(r['seed'],[(b['k'],b['card'],b['id'],b['before'][1:4],b['after'][1:4],b['before'][27],b['after'][27],b['living']) for b in r['events']]) for r in data])
