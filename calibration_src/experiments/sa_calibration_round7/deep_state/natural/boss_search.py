from .run import HERE,read,write,follow,replay
from ..bronze_boss import city_v27 as candidate


def run():
    folder=HERE/'boss_search';folder.mkdir(exist_ok=True);rows=[]
    r=read(HERE/'strong_beam/from30-w96.json')
    for width in (192,400):
        for style in (4,7,1,5,8,2,3,9,6):
            q=follow(r['seed'],-width,0,flavor=34,edition=candidate,explicit_actions=r['actions'],defensive=True,commit_choices=True,boss_style=style)
            row=dict(style=style,width=width,peak=q['peak'],end=q['end']['scene'],reason=q['reason'],hp=q['end']['hp'],steps=len(q['actions']))
            rows.append(row);write(folder/'RESULT.json',rows)
            if q['peak']>33 or len({x['steps'] for x in rows[:-1]})==0 or q['reason']!='loss' or all(len(q['actions'])!=x['steps'] for x in rows[:-1]):
                q['independent_replay']=replay(q);write(folder/f'{style}-{width}.json',q)
            print(row,flush=True)
            if q['peak']>33:return
if __name__=='__main__':run()
