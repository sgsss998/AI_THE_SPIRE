"""Check every original belt, grid occurrence, cost, generated card, player resource and enemy at each command."""
import sys,traceback
from ..registered_selection_controls import paired as prior
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_setup_optional import paired as card_comparison

def real_cost(c,names):
    if c[3:5]==(-3,-3) and names[c[0]-1]=='Pain':return -2
    return card_comparison.retail_cost(c,names)
bind_cards=bind(card_comparison.bind_cards,retail_cost=real_cost)
from ..fixed_hand_bottles.session import reader as physical
from ...ordinary_pairs.horn import cards
from ...background_native.offscreen_probe import RETAIL
from . import source,edition,memory
from ..registered_hand_bottle_rules.deferred.paired import convert

def run(p):
    d=source.files.read(p);i,op,pt=d['spec'];c=source.files.read(source.HERE/f'CASE_{i}.json');native=d['rows'];pr=[];binding={}
    assert d['case']==source.files.sha(source.HERE/f'CASE_{i}.json') and d['source']==RETAIL and d['status']=='settled'
    if c['prefix'][-1]==172:
        baseline=source.files.read(next(source.HERE.glob(f'CAUSAL_{i}_*_0.json')));skip=len(baseline['cfg']['commands'])-2;start=c['prefix'][:baseline['start']]
    else:skip=1;start=c['prefix'][:-1]
    e,s,f=source.old.hand.replay(edition,c['job'],start);names=e._source._backend.CARD_IDS;choice_name=None
    # These snapshots start in a stationary restored fight. The full causal traces also test the fast input.
    if c['prefix'][-1]!=172:
        while getattr(f,'grid_clock',()):f=source.old.hand.step(s,f,223)
    for k,r in enumerate(native):
        w=r['witness'];cmd=r['command'];v=f.state.vector;legal=source.old.hand.legal(f)
        assert not edition.checks.audit_frame(f) and not f.action_gaps and f.policy_mask==f.supported_actions,(cmd,f.page,f.action_gaps)
        assert tuple(w[z] for z in ['hp','max_hp','energy','block'])==(v[0],v[1],v[901],v[900]);assert [source.old.POTIONS.get(x,'Potion Slot') for x in v[17:19]]==w['belt']
        hand,discard,draw=cards(e)[:3];visible=hand
        if r['screen']=='HAND_SELECT':
            order=e._raw.hand_order;visible=tuple(hand[x] for x in order.remaining);sel=tuple(hand[x] for x in order.selected)
            bind_cards(binding,sel,w['selected'],names,False)
        if r['screen']=='GRID':
            assert [binding[x['uuid']] for x in r['menu']['cards']]==[z[1] for z in discard]
            slots={a for a in legal if 70<=a<110};actual=set()
            for j,(id,drink,drop,targeted) in enumerate(r['inventory']):
                if drop:actual.add(105+j)
                if drink:
                    if targeted:actual.update(75+5*t+j for t,z in enumerate(w['enemies']) if not z['gone'])
                    else:actual.add(70+j)
                    if id=='Explosive Potion':actual.add(70+j)
            assert slots==actual and [a for a in legal if 110<=a<170]==list(range(110,110+len(discard))),(cmd,legal,actual)
        if r['screen']=='CARD_REWARD':
            assert [x['id'] for x in r['menu']['cards']]==[names[int(z['parameters'][0])-1] for z in e._raw.choice_metadata['choices'] if z['kind_name']=='CARD']
        if cmd=='stop_after' and k>0:
            for card,row in zip(visible,w['hand']):
                if row[0] not in binding:
                    assert row[1] in ('Shiv',choice_name) and names[card[0]-1]==row[1] and card[1] not in binding.values(),(cmd,card,row)
                    binding[row[0]]=card[1]
        for kind,pile in [('hand',visible),('draw',draw),('discard',discard),('exhaust',physical().exhaust(e._source._env))]:
            bind_cards(binding,pile,w[kind],names,k==0)
        for t,actor in enumerate(w['enemies']):
            j=993+52*t;assert (actor['hp'],actor['block'],not actor['gone'])==(v[j+1],v[j+3],bool(v[j+6])),(cmd,actor,v[j:j+7])
        player=source.old.snapshot(e,f)['player']
        for rid,key in [('Strength','strength'),('Flex','lose_strength'),('IntangiblePlayer','intangible'),('Thorns','thorns'),('DuplicationPower','duplication')]:
            assert w['powers'].get(rid,0)==player.get('status_'+key,0),(cmd,rid,w['powers'],player)
        if k<skip:a=c['prefix'][len(start)+k]
        elif cmd.startswith('grid '):a=110+int(cmd.split()[1])
        elif cmd.startswith('offer '):
            n=int(cmd.split()[1]);choice_name=r['menu']['cards'][n]['id'];a=110+n
        elif cmd.startswith('reject'):
            absent=convert(cmd.removeprefix('reject '));assert absent not in legal and d['errors'];a=None
        else:a=convert(cmd)
        pr.append(dict(action=cmd,public=legal,visible_pending=[z for z in v[memory.START:memory.START+50] if z],original_queue=w['queue'],instances=dict(binding)))
        if a is not None:
            b=f;f=source.old.hand.step(s,f,a);assert not edition.checks.audit_transition(b,a,f),(cmd,b.page,f.page)
    return dict(signature=edition.interface_signature().state_sha256,original=source.files.sha(p),rows=pr)
if __name__=='__main__':
    failures=[];folder=source.HERE/'replays'/edition.interface_signature().state_sha256;folder.mkdir(parents=True,exist_ok=True)
    for p in sorted(source.HERE.glob(sys.argv[1] if sys.argv[1:] else 'RETAIL_*.json')):
        try:source.files.write(folder/p.name.replace('RETAIL','PAIR'),run(p));print(p.name,'OK',flush=True)
        except Exception:
            ex=traceback.format_exc();failures.append(dict(file=p.name,error=ex));print(p.name,ex.splitlines()[-1][:170],flush=True)
    if not sys.argv[1:]:source.files.write(folder/'ERRORS.json',failures)
    if failures:raise SystemExit(1)
