"""Replay prior noncombat decisions while improving fights; use only current publicly legal choices."""
from collections import defaultdict
from .run import HERE,follow,read,write,replay
from ..city_parties import city_v29 as ed
from ..gremlin_leader.verify import step


def run():
    source=read(HERE/'strong_beam/from30-w96.json');seed=source['seed'];line=source['actions']
    e=ed.make_engine();s=ed.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    steps={};receipts=[]
    for i,a in enumerate(line):
        v=f.state.vector;floor=int(v[3]);steps.setdefault(floor,i)
        if not v[7]:receipts.append((i,(floor,int(v[6]),f.page),a))
        f=step(s,f,a)
    folder=HERE/'retained';folder.mkdir(exist_ok=True);rows=[]
    for floor,width in [(27,75),(27,180),(26,120),(25,160),(24,96),(23,145),(21,100),(20,140),(19,100),(18,96),(16,110),(15,120)]:
        start=steps[floor];slots=defaultdict(list)
        for i,k,a in receipts:
            if i>=start:slots[k].append(a)
        def choose(f,legal):
            v=f.state.vector;k=(int(v[3]),int(v[6]),f.page)
            if slots[k]:
                a=slots[k].pop(0)
                if a in legal:return a
        q=follow(seed,-width,0,flavor=52,edition=ed,explicit_actions=line[:start],defensive=True,
                 commit_choices=True,boss_style=6,planned_rooms=choose)
        boss_hp=next((m['hp'] for m in q['milestones'] if m.get('floor')==32 and m.get('screen')==5),None)
        row=dict(from_floor=floor,width=width,peak=q['peak'],boss_hp=boss_hp,end=q['end']['scene'],hp=q['end']['hp'],reason=q['reason'],inputs=len(q['actions']))
        rows.append(row);write(folder/'RESULT.json',rows)
        q['independent_replay']=replay(q);write(folder/f'{floor}-{width}.json',q);print(row,flush=True)
        if q['peak']>33:return

if __name__=='__main__':run()
