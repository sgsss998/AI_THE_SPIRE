"""Compare valid city-shop builds on the same natural route before Bronze Automaton."""
from pathlib import Path
from ..bronze_boss import candidate
from ..gremlin_leader.verify import at,step
from .run import HERE,read,write,replay,follow
from ...episode import option_row
from silent_env.observation import schema

TABLE={1:'CardId',2:'RelicId',3:'Potion'}
NAMES={kind:{i+1:k for k,i in schema()['enums'][key].items()} for kind,key in TABLE.items()}
PACKS=[
    ['GHOST_IN_A_JAR','DAGGER_SPRAY','WELL_LAID_PLANS','CALCULATED_GAMBLE','BLOCK_POTION'],
    ['HAND_OF_GREED','DAGGER_SPRAY','GHOST_IN_A_JAR'],
    ['DAGGER_SPRAY','CALCULATED_GAMBLE','GHOST_IN_A_JAR','DISCOVERY','RIDDLE_WITH_HOLES'],
    ['SUNDIAL','DAGGER_SPRAY','BLOCK_POTION'],
    ['GHOST_IN_A_JAR','CUNNING_POTION','DISCOVERY','DAGGER_SPRAY'],
    ['HAND_OF_GREED','DAGGER_SPRAY','RIDDLE_WITH_HOLES','CALCULATED_GAMBLE'],
    ['DAGGER_SPRAY','HAND_DRILL','GHOST_IN_A_JAR','RIDDLE_WITH_HOLES'],
]

def menu(f):
    return {NAMES[r[0]][r[1]]:a for a,b in enumerate(f.supported_actions) if b
            and (r:=option_row(f.state.vector,a)) and r[0] in TABLE}

def run():
    source=read(HERE.parent/'gremlin_summons/bird-floor31.json')
    first=next(r['step'] for r in read(HERE/'CITY_POSITIONS.json') if r['floor']==29 and r['page']=='SHOP_SCREEN')
    home=HERE/'boss_prep';home.mkdir(exist_ok=True);rows=[]
    for width in (96,62,150):
        for number,pack in enumerate(PACKS):
            line=source['actions'][:first];seed=source['seed'];e,s,f=at(candidate,seed,line);bought=[]
            for n in pack:
                a=menu(f).get(n)
                if a is None:continue
                g=step(s,f,a)
                if g.state.vector[2]<f.state.vector[2]:bought.append(n)
                line.append(a);f=g
            for a in (178,171):
                if f.supported_actions[a]:f=step(s,f,a);line.append(a)
            q=follow(seed,-width,0,flavor=34,edition=candidate,explicit_actions=line,defensive=True,commit_choices=True)
            q['independent_replay']=replay(q)
            at_boss=next((m['hp'] for m in reversed(q['milestones']) if m.get('floor')==32 and m['screen']==5),None)
            row=dict(pack=number,width=width,bought=bought,peak=q['peak'],boss_opening_hp=at_boss,reason=q['reason'],scene=q['end']['scene'],hp=q['end']['hp'],steps=len(q['actions']))
            rows.append(row);write(home/'RESULT.json',rows)
            write(home/f'p{number}-w{width}.json',q)
            print(row,flush=True)
            if q['peak']>33:return
if __name__=='__main__':run()
