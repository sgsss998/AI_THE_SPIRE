"""Compare full original-client controls to a separately initialized fourth-act model."""
import gzip,json
from functools import lru_cache
from tempfile import TemporaryDirectory
from .original import HERE
from ..three_key_endgame.source import campaign,sim
from ..three_key_endgame import dream_edition as parent
from ...deep.entry import prepared
from ...death_family.thief_rewards.observation.build import build
from ...combat_edges.last_stops.choices.session import cards
from ..fixed_hand_bottles.session import reader
from ...seven_runner.native_retail import monster_id
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from silent_env.observation import schema
@lru_cache
def setup():
    with TemporaryDirectory() as dst:return build(dst,HERE/'entry.cpp','_r7_fourth_common_room')
def original_menu(raw):
    g=raw['game_state'];c=g.get('combat_state') or {};ss=g['screen_state'];ui=g['screen_type'];actions=set()
    if ui=='GAME_OVER':return []
    if ui=='HAND_SELECT':
        if len(ss['selected'])<ss['max_cards'] or ss['max_cards']==1:actions.update(range(110,110+len(ss['hand'])))
        actions.update(range(179,179+len(ss['selected'])))
        if 'confirm' in raw['available_commands']:actions.add(172)
    elif ui=='NONE' and c:
        if 'end' in raw['available_commands']:actions.add(170)
        for j,x in enumerate(c['hand']):
            if not x['is_playable']:continue
            if x['has_target']:actions.update(10+10*k+j for k,m in enumerate(c['monsters']) if not m['is_gone'] and m['current_hp']>0)
            else:actions.add(j)
    else:return None
    for i,p in enumerate(g['potions']):
        if p['can_discard']:actions.add(105+i)
        if p['can_use']:actions.add(70+i)
    return sorted(actions)
def action(op):
    if op=='@wait':return -1
    t=op.split()
    if t[0]=='play':
        h=int(t[1])-1;return h if len(t)==2 else 10+10*int(t[2])+h
    if t[0]=='choose':return 110+int(t[1])
    return {'end':170,'confirm':172}[op]
def capture(e,f,row):
    raw=row['snapshot'];g=raw['game_state'];c=g.get('combat_state');v=f.state.vector;checks={}
    def check(k,l,r):
        checks[k]={'ok':l==r}
        if l!=r:checks[k].update(original=l,model=r)
    check('stats',[g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act']],[int(x) for x in v[:5]])
    check('potions',[p['id'] for p in g['potions']],['Potion Slot' for x in v[17:17+int(v[16])] if not x])
    check('ended',g['screen_type']=='GAME_OVER',f.done)
    legal=original_menu(raw)
    if legal is not None:check('every action',legal,[i for i,x in enumerate(f.supported_actions) if x])
    if c:
        ids=e._source._backend.CARD_IDS;names=e._source._backend.MONSTER_NAMES;seq=cards(e);sel=e._raw.hand_order;ss=g['screen_state']
        faces=lambda pool:[[ids[q[0]-1],q[2],q[6] if ids[q[0]-1]=='RitualDagger' else 0] for q in pool]
        cardrow=lambda pool:[[x['id'],x['upgrades'],x.get('misc',0) if x['id']=='RitualDagger' else 0] for x in pool]
        hand=faces(seq[0]);is_picker=g['screen_type']=='HAND_SELECT'
        check('hand',cardrow(ss['hand'] if is_picker else c['hand']),[hand[j] for j in sel.remaining] if sel.active else hand)
        check('selected',cardrow(ss.get('selected',[])),[hand[j] for j in sel.selected] if sel.active else [])
        for name,zone in [('draw_pile',seq[2]),('discard_pile',seq[1]),('exhaust_pile',reader().exhaust(e._source._env))]:
            check(name,cardrow(c[name]),faces(zone))
        check('combat resources',[c['player']['block'],c['player']['energy']],[int(v[900]),int(v[901])])
        for j,m in enumerate(c['monsters']):
            ix=993+52*j
            check('body '+str(j),[m['id'],m['current_hp'],m['max_hp'],m['block']],[monster_id(names[int(v[ix])-1]),*map(int,v[ix+1:ix+4])])
            if m['current_hp']>0 and not m['is_gone']:
                model_intent={n+1:k for k,n in schema()['enums']['Intent'].items()}.get(int(v[ix+7]))
                damage=m['intent'].startswith('ATTACK')
                check('intent '+str(j),[m['intent'],m.get('move_adjusted_damage',0) if damage else 0,m.get('move_hits',0) if damage else 0],
                    [model_intent,int(v[ix+8]),int(v[ix+9])])
            pp=powers(m['powers'],v,ix,'monsters');check('powers '+str(j),pp['original'],pp['model'])
        pp=powers(c['player']['powers'],v,898,'player');check('player powers',pp['original'],pp['model'])
    return checks
def run(runtime,names,out):
    results=[]
    for name in names:
        with gzip.open(HERE/(name+'-retail.json.gz'),'rt') as fd:receipt=json.load(fd)
        from types import SimpleNamespace
        original_room=SimpleNamespace(make_engine=lambda:runtime.make_engine(original_sources=[]),make_session=runtime.make_session)
        cfg=receipt['conditions'];e,s,f=prepared(original_room,cfg['seed'],lambda core:setup().prepare(core,cfg['heart'],cfg['hp'],cfg.get('pyramid',False)))
        f=sim.step(s,f,110);rows=[]
        for row in receipt['rows']:
            checks=capture(e,f,row);a=action(row['command']) if row['command'] else None
            record=dict(index=row['index'],action=a,model=dict(floor=int(f.state.vector[3]),hp=int(f.state.vector[0]),outcome=int(f.state.vector[31]),done=f.done,screen=int(f.state.vector[6])),facing=f.state.vector[3151],checks=checks,gaps=f.action_gaps,legal=[i for i,x in enumerate(f.supported_actions) if x]);rows.append(record)
            if a is None:break
            if a==-1:continue
            if not f.supported_actions[a]:record['unavailable']=a;break
            if not checks.get('hand',{'ok':True})['ok']:record['unbound_hand']=True;break
            f=sim.step(s,f,a)
        results.append(dict(case=name,receipt=campaign.sha(HERE/(name+'-retail.json.gz')),original=receipt['reason'],states=rows))
        print(name,[(r['index'],[k for k,v in r['checks'].items() if not v['ok']],r.get('unavailable')) for r in rows],flush=True)
    campaign.write(HERE/out,dict(version=runtime.interface_signature().state_sha256,results=results))
if __name__=='__main__':
    import sys
    run(parent,sys.argv[1:] or ['shield-left','shield-right','shield-pass','heart-cap','heart-fragile'],'PARENT.json')
