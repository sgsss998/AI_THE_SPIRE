"""Compare independent private original-game photographs with public simulator frames, including normal terminal."""
from collections import Counter
from . import sample,candidate
from ...death_family import session as family
from silent_env.native_compare import MONSTER_IDS

def norm(x):return ''.join(c for c in x.lower() if c.isalnum())
NATIVE_IDS={**MONSTER_IDS,'RED_SLAVER':'SlaverRed','BLUE_SLAVER':'SlaverBlue'}
MON={n+1:norm(NATIVE_IDS.get(k,k)) for k,n in family.MONSTERS.items()}
def compare(j):
    original=sample.read(sample.HERE/f'NATIVE_full{j}.json');plan=sample.read(sample.HERE/f'PLAN_{j}.json');inputs=plan['inputs']
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(sample.SEED);counts=Counter();issues=[];pages=Counter()
    def check(name,a,b):
        counts[name]+=1
        if a!=b:issues.append(dict(before_input=i,field=name,simulator=a,retail=b))
    for i,item in enumerate(original['rows'],1):
        ui=item['before'];screen=ui['screen'];pages[screen]+=1;v=f.state.vector;plan_row=inputs[i-1] if i<=len(inputs) else None
        for k,pos in [('hp',0),('max',1),('gold',2),('floor',3)]:check(k,int(v[pos]),ui[k])
        if ui['en'] is not None and screen in ('NONE','HAND_SELECT','CARD_REWARD'):
            check('energy',int(v[901]),ui['en']);check('block',int(v[900]),ui['block']);check('turn',int(v[902])+1,ui['turn'])
            sim_enemies=[[MON[int(v[n])],int(v[n+1]),int(v[n+3])] for n in range(993,1253,52) if v[n]]
            check('physical_enemies_id_hp_block',sim_enemies,[[norm(n),h,b] for n,h,b in ui['enemies']])
            if screen=='NONE':check('ordered_hand',sample.compact(e,f)['hand'],[c[0] for c in ui['hand']])
        if screen=='CARD_REWARD':
            faces=[e._source._backend.CARD_IDS[int(v[z+1])-1] for z in range(322,682,6) if v[z]==1]
            check('three_card_faces',faces,[c[0] for c in ui['offers']]);check('skip',bool(f.supported_actions[177]),'skip' in ui['cmds'])
        if screen=='HAND_SELECT' and plan_row and plan_row['prior']['layout']:
            h=plan_row['prior']['layout'];check('selectable_hand', [c[0] for c in h['remaining']], [c[0] for c in ui['shown']]);check('selected_hand',[c[0] for c in h['selected']],[c[0] for c in ui['selected']])
        if screen in ('MAP','EVENT','REST','COMBAT_REWARD') and plan_row:
            # Reward card preview rows do not add an actionable reward slot.
            n=sum(bool(v[z]) and (screen!='COMBAT_REWARD' or v[z]!=1) for z in range(322,682,6))
            check('physical_option_count',n,len(ui['opts']))
        if plan_row:f=sample.step(s,f,plan_row['aid'])
        else:check('natural_death',bool(f.done and v[0]==0),ui['screen']=='GAME_OVER' and ui['hp']==0)
    return dict(branch=j,actions=len(inputs),model_decisions=len(original['rows'])-1,real_inputs=len(original['rows'])-1+len(original.get('forced_ui',[])),required_interface_confirms=[dict(before_input=x['before_input'],command=x['cmd'],screen=x['before']['screen']) for x in original.get('forced_ui',[])],floor=int(f.state.vector[3]),terminal=bool(f.done),snapshot_counts=dict(pages),checks=dict(counts),comparisons=sum(counts.values()),differences=issues,first_difference=issues[0] if issues else None)
if __name__=='__main__':
    import sys
    which=list(map(int,sys.argv[1:])) or list(range(3))
    for j in which:
        out=compare(j);sample.write(sample.HERE/f'WHOLE_{j}.json',out);print(j,out['comparisons'],len(out['differences']),out['first_difference'])
