from . import survey,edition
from ...wall.verify import legal
from ..following_combat.capture import replay,step
def one(p):
    i=int(p.stem[5:]);case=survey.campaign.read(survey.HERE/'cases'/f'{i}.json')
    if survey.campaign.read(p)[-1]['selection']['task_name']!='DISCARD':return
    e,s,f=replay(edition,case['job'],case['prefix']);r=dict(index=i,legal=legal(f),gaps=f.action_gaps)
    if legal(f):
        for a in (110,172):
            if not f.supported_actions[a]:break
            f=step(s,f,a);r[str(a)]=dict(legal=legal(f),gaps=f.action_gaps,selection=e._raw.choice_metadata['selection']['task_name'])
    print(i,[len(z['legal']) for z in [r,*[r[k] for k in ('110','172') if k in r]]],r['gaps'],flush=True)
    return r
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as p:a=list(p.map(one,sorted(survey.HERE.glob('MENU-*.json'))))
    survey.campaign.write(survey.HERE/'QUICK.json',[r for r in a if r])
