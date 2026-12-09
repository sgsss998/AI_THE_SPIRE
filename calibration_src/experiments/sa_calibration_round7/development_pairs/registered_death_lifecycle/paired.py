"""Match each physical observation and each legal action; retain raw dead-power timing."""
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import candidate,capture,survey
from ..registered_liquid_return_family import paired as old
from ..following_combat.capture import replay,step
from ..registered_slime_split_family.paired import menu
NATIVE=dict(old.NATIVE,SENTRY='Sentry',FUNGI_BEAST='FungiBeast',JAW_WORM='JawWorm',SHIELD_GREMLIN='GremlinTsundere',
            ACID_SLIME_M='AcidSlime_M',GREEN_LOUSE='FuzzyLouseDefensive')
ids={v+1:k for k,v in old.session.battle.MONSTERS.items()}
def norm(name):
    text=old.norm(name)
    return 'DRAWCARD' if text=='DRAWCARDNEXTTURN' else text
compare=bind(old.compare,NATIVE=NATIVE,norm=norm,session=SimpleNamespace(**dict(vars(old.session),IDS=ids)))
def check(arg):
    i=int(arg.split('/')[0]);mode=(arg.split('/')[1] if '/' in arg else 'present')
    src=survey.HERE/f'ORIGINAL_{i}_{mode}.json';native=survey.campaign.read(src)
    case=next(x for x in survey.campaign.read(survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    a=capture.recover(case);e,s,f=replay(candidate,case['job'],a[:-1]);lookup={};states=[]
    for j,r in enumerate(native['rows']):
        if j:f=step(s,f,a[-1] if j==1 else int(mode[7:]))
        d,rights=compare(e,f,r,lookup,j==0);dead=[]
        if 'enemy_slots' in d:
            models,natives=d['enemy_slots']['sim'],d['enemy_slots']['original']
            if len(models)==len(natives):
                for slot,(x,y) in enumerate(zip(models,natives)):
                    if x[:8]==y[:8] and not x[4] and x[8]!=y[8]:dead.append(dict(slot=slot,orig=y[8],model=x[8]))
                if all(x==y or x[:8]==y[:8] and not x[4] for x,y in zip(models,natives)):d.pop('enemy_slots')
        states.append(dict(step=f.engine_steps,actions=rights,original_command=r['command'],differences=d,raw_corpse_powers=dead))
    sig=candidate.interface_signature().state_sha256;p=survey.HERE/'paired'/sig;p.mkdir(parents=True,exist_ok=True)
    survey.campaign.write(p/f'{i}_{mode}.json',dict(index=i,mode=mode,signature=sig,original=survey.campaign.sha(src),states=states,bindings=lookup))
    print(i,[(list(r['differences']),r['raw_corpse_powers']) for r in states],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(check,sys.argv[1:]))
