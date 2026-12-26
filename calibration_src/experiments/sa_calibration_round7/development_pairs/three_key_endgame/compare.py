"""Audit the original second boss action menus, both enemies' health and powers, and all stable physical piles."""
import gzip,json,re
from .source import HERE,EXISTING,edition,sim,campaign
from ...combat_edges.last_stops.choices.session import cards
from ...event_results.session import relics
from ...seven_runner.native_retail import monster_id
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from ..fixed_hand_bottles.session import reader
def run():
    native=json.load(gzip.open(HERE/'TWINS_RETAIL.json.gz','rt'));record=campaign.read(HERE/'TWINS_POSITION.json')
    src=campaign.read(EXISTING/'twin-first.json');n=record['position']['prefix']
    assert native['position']==campaign.sha(HERE/'TWINS_POSITION.json')
    e,s,f=sim.at(edition,src['seed'],src['actions'][:n]);out=[];issues=[]
    ids=e._source._backend.CARD_IDS;monster_names=e._source._backend.MONSTER_NAMES
    text=(HERE.parents[3]/'vendor/sts_lightspeed/include/constants/Relics.h').read_text().split('relicIds[] {',1)[1].split('};',1)[0]
    rnames=re.findall(r'"([^"]+)"',text)
    for i,row in enumerate(native['rows']):
        raw=row['snapshot'];g=raw['game_state'];c=g.get('combat_state');v=f.state.vector;ss=g['screen_state'];scene=g['screen_type']
        rights={i for i,b in enumerate(f.supported_actions) if b}
        checks={}
        def check(k,l,r):
            checks[k]=l==r
            if l!=r:issues.append(dict(step=i,field=k,original=l,model=r))
        check('stats',[g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act']],list(map(int,v[:5])))
        check('terminal',scene=='GAME_OVER',f.done)
        check('inventory',[[x['id'],x['counter']] for x in g['relics']],[[rnames[k-1],int(z)-1] for k,z in relics(v)])
        if c:
            native_bodies=c['monsters']
            for j,m in enumerate(native_bodies):
                base=993+52*j
                check(f'monster-{j}',[m['id'].lower(),m['current_hp'],m['max_hp'],m['block']],
                      [monster_id(monster_names[int(v[base])-1]).lower(),*map(int,v[base+1:base+4])])
                p=powers(m['powers'],v,base,'monsters');check(f'monster-{j}-powers',p['original'],p['model'])
            p=powers(c['player']['powers'],v,898,'player')
            panache=next((x for x in c['player']['powers'] if x['id']=='Panache'),None)
            if panache:
                check('panache damage',panache['damage'],int(v[974]))
                p['model']['panache']=int(v[3445])
            check('player-powers',p['original'],p['model'])
            # Gated inputs stop at terminal, but the original still publishes the final battle's actual card piles.
            p=cards(e)
            for key,pile in [('draw_pile',p[2]),('discard_pile',p[1]),('exhaust_pile',reader().exhaust(e._source._env))]:
                check(key,[[x['id'],x['upgrades']] for x in c[key]],[[ids[x[0]-1],x[2]] for x in pile])
            if scene=='NONE':
                menu=set()
                if 'end' in raw['available_commands']:menu.add(170)
                for j,card in enumerate(c['hand']):
                    if not card['is_playable']:continue
                    if card['has_target']:menu.update(10+10*k+j for k,m in enumerate(native_bodies) if m['current_hp']>0 and not m['is_gone'])
                    else:menu.add(j)
                check('all playable entities',sorted(menu),sorted(rights))
            elif scene=='HAND_SELECT':
                remain=len(ss['hand']);picked=len(ss['selected']);cap=ss['max_cards']
                menu={179+j for j in range(picked)}
                if picked<cap or cap==1:menu.update(110+j for j in range(remain))
                if 'confirm' in raw['available_commands']:menu.add(172)
                check('all selectable entities',sorted(menu),sorted(rights))
            elif scene=='GAME_OVER':check('no policy input after death',[],sorted(rights))
        out.append(dict(step=i,checks=checks));act=record['rows'][i]['action']
        if act is not None:f=sim.step(s,f,act)
    campaign.write(HERE/'TWINS_COMPARE.json',dict(steps=len(out),fields=sum(len(x['checks']) for x in out),issues=issues,rows=out))
    print(len(out),len(issues),issues[:3],flush=True)
if __name__=='__main__':run()
