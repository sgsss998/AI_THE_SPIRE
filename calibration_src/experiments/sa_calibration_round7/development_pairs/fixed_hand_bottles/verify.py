"""Replay the real commands on the recorded process stream, with identity and queue checks at each step."""
from . import edition,source
from .session import reader
from .original import TRIALS
from ...background_native.offscreen_probe import RETAIL
from ...ordinary_pairs.brew import session as brew
from ...selection_inventory import belt
from ..elite_modifiers.paired_orders import POTIONS
from ...wall.verify import legal
from ...combat_edges.last_stops.choices.session import cards
from ...death_family import session as corpses

def same(label,actual,expected):
    if actual!=expected:raise AssertionError((label,actual,expected))

def snapshot(e,f):
    piles=cards(e);env=e._source._env;r=e._raw
    task=r.choice_metadata['selection']['task_name'];a,b=r.hand_order.remaining,r.hand_order.selected
    faces=lambda pile:[(c[1],e._source._backend.CARD_IDS[c[0]-1],c[2]) for c in pile]
    hand=faces(piles[0]);v=f.state.vector
    bodies=corpses.r3.ordinary.observer().inspect(env)['rows']
    return dict(task=task,remaining=[hand[j] for j in a] if r.hand_order.active else hand,
                picked=[hand[j] for j in b] if r.hand_order.active else [],
                discard=faces(piles[1]),draw=faces(piles[2]),exhaust=faces(reader().exhaust(env)),
                hp=int(v[0]),gold=int(v[2]),bodies=bodies,regen=reader().position(env)[3],
                belt=[POTIONS.get(w,'Potion Slot') for w in v[17:17+int(v[16])]],
                rng=[str(w) for w in brew.reader().stream(env)],queue=[int(w) for w in v[3173:3223] if w],
                actions=legal(f),flags=f.action_gaps)

def button(cmd):
    x=cmd.split();op=x[0]
    if op=='end':return 170
    if op=='choose':return 110+int(x[1])
    if op=='confirm':return 172
    if op=='play':return int(x[1])-1
    slot=int(x[2])
    if x[1]=='discard':return 105+slot
    if len(x)==4:return 75+5*int(x[3])+slot
    return 70+slot

def pair(label):
    seed,task,_,_=TRIALS[label];pos=next(p for p in source.campaign.read(source.HERE/'POSITIONS.json') if p['seed']==seed)
    retail=source.campaign.read(source.HERE/(label+'.json'))
    same('retail .jar',retail['source'],RETAIL)
    same('position witness',retail['fixture_sources']['PickerPosition.java'],source.campaign.sha(source.HERE/'PickerPosition.java'))
    if task=='RETAIN':
        same('pending Weak attack witness',retail['fixture_sources']['PendingWeakAttack.java'],source.campaign.sha(source.HERE/'PendingWeakAttack.java'))
    if pos['exhaust']:
        same('original starting exhaust',retail['fixture_sources']['OpeningExhaustPile.java'],source.campaign.sha(source.HERE/'OpeningExhaustPile.java'))
    e,s,f=source.at(seed,pos['index'],edition);rows=[];uuids={};rejections=0
    for i,native in enumerate(retail['rows']):
        z=native['object_state'];state=snapshot(e,f);prefix=f'{label}/{i}'
        for key,data in (('remaining','hand'),('draw','draw'),('discard','discard'),('exhaust','exhaust'),('picked','selected')):
            if key=='picked' and not state['task']:continue
            actual=[]
            for uid,name,up,ident in z[data]:
                if ident not in uuids:uuids[ident]=uid
                same(prefix+' uuid '+str(ident),uuids[ident],uid)
                actual.append((ident,name,up))
            # The original draw pile and physical engine store cards bottom-to-top; confirmed discards may insert repeatedly at the top.
            same(prefix+' '+key,state[key],actual)
        if len(set(uuids.values()))!=len(uuids):raise AssertionError('Duplicate original card UUID')
        for key in ('hp','gold','belt','rng'):same(prefix+' '+key,state[key],z[key])
        same(prefix+' regeneration',state['regen'],z['powers'].get('Regeneration',0))
        same(prefix+' enemy hitpoints',[b['hp'] for b in state['bodies']],[m['hp'] for m in z['enemies']])
        same(prefix+' enemy poison',[b['powers'].get('POISON',0) for b in state['bodies']],[m['powers'].get('Poison',0) for m in z['enemies']])
        if state['task']:
            ids=set()
            for slot,(name,use,drop,aimed) in enumerate(native['belt']):
                if drop:ids.add(105+slot)
                if use and aimed:ids.update(75+slot+5*m for m,enemy in enumerate(z['enemies']) if enemy['targetable'])
                elif use:ids.add(70+slot)
            same(prefix+' all physical bottles',set(a for a in state['actions'] if 70<=a<110),ids)
            same(prefix+' option warnings',state['flags'],())
            if 'confirm' in native['available']:assert 172 in state['actions']
            else:assert 172 not in state['actions']
            if not state['picked'] or len(state['picked'])<3:
                # Forced single select allows replacing the current picked card with any remaining instance.
                same(prefix+' remaining slots',[a for a in state['actions'] if 110<=a<120],list(range(110,110+len(state['remaining']))))
            same(prefix+' undo slots',[a for a in state['actions'] if 179<=a<189],list(range(179,179+len(state['picked']))))
        rows.append(dict(step=i,task=state['task'],belt=state['belt'],queue=state['queue'],original_queue=z['queue'],
                         hp=state['hp'],regen=state['regen'],gold=state['gold'],mask=state['actions']))
        if 'rejected' in native:
            invalid=button(native['rejected'])
            same('wrong physical target unavailable',invalid in state['actions'],False)
            error=next(x for x in retail['errors'] if x['at']==i)
            same('original target rejection',error['error'],'Index 1 out of bounds in command "{}"'.format(native['rejected']))
            same('rejected original action unchanged',z,retail['rows'][i+1]['object_state']);rejections+=1
        cmd=native.get('command')
        if cmd:
            a=button(cmd);same(prefix+' action enabled',a in state['actions'],True)
            f=source.step(s,f,a)
    for before,after,n in zip(rows,rows[1:],retail['rows']):
        cmd=n.get('command','');wire=next((k for k,v in POTIONS.items() if v==before['belt'][int(cmd.split()[2])]),0) if cmd.startswith('potion') else 0
        if not cmd.startswith('potion'):continue
        if 'discard' in cmd:
            same('discard does not enqueue',after['queue'],before['queue'])
            same('original discard does not enqueue',after['original_queue'],before['original_queue']);continue
        delta=after['original_queue'][len(before['original_queue']):]
        if wire==28:
            expected=['GamblingChipAction'] if n['object_state']['hand'] else []
            same('original empty hand gate',[x[0] for x in delta],expected)
            effects=[168]*len(expected)
        elif wire==36:
            same('real deferred regeneration',delta,[['ApplyPowerAction',5,-1]]);effects=[216]
        elif wire==33:
            same('real poison target',delta,[['ApplyPowerAction',6,0]]);effects=[199]
        else:
            same('roll one per physical slot',[x[0] for x in delta],['ObtainPotionAction']*2)
            initial=tuple(map(int,n['object_state']['rng']));wires,_=brew.forecast(initial,2);effects=[brew.GRANT+w for w in wires]
        same('S pending ordered effects',after['queue'],before['queue']+effects)
    return dict(original_states=len(rows),uuids=len(uuids),rejected_targets=rejections,rows=rows)

def trajectories():
    out={}
    for seed in source.SEEDS:
        receipt,g,_=source.registered(seed);indices={c['index'] for c in receipt['partial_menus']}
        old,os,of=source.at(seed,0);e,s,f=source.at(seed,0,edition);fixed=[]
        for i,a in enumerate([*g['actions'],None]):
            same('existing route state',(f.state.vector,f.page,f.done),(of.state.vector,of.page,of.done))
            if i in indices:
                assert belt.GAP in of.action_gaps and not f.action_gaps and f.policy_mask==f.supported_actions
                same('raw unchanged',e._raw.packet_sha256,old._raw.packet_sha256)
                fixed.append(dict(index=i,old=legal(of),now=legal(f),packet=e._raw.packet_sha256))
            if a is not None:of=source.step(os,of,a);f=source.step(s,f,a)
        assert f.done and f.state.vector[0]==0
        out[str(seed)]=dict(exact_states=len(g['actions'])+1,floor=int(f.state.vector[3]),terminal='death',resolved=fixed)
    return out
def run():
    routes=trajectories();branches={label:pair(label) for label in TRIALS}
    result=dict(edition=edition.interface_signature().state_sha256,routes=routes,branches=branches)
    source.campaign.write(source.HERE/'RESULT.json',result)
    print('retail branches',len(branches),'routes',routes.keys(),flush=True)
if __name__=='__main__':run()
