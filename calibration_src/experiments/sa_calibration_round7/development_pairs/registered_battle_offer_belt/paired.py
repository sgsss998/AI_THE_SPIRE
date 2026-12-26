"""Match the choice list, original UUIDs, queue, card costs, bottle controls and random streams at every input."""
from collections import Counter
from ..registered_permanent_picker_belt.paired import bind_cards
from ..registered_three_shapes.position import read as physical
from ..fixed_hand_bottles.session import reader as physical_exhaust
from ...ordinary_pairs.horn import cards
from ...ordinary_pairs.brew.session import reader as potion_rng
from ...background_native.offscreen_probe import RETAIL
from . import source,edition,session
from ..registered_setup_optional import original as fixture

def one(path):
    doc=source.files.read(path);i,mode,choice,second=doc.get('spec',[6213,'causal',0,0]);c=source.files.read(source.HERE/f'CASE_{i}.json');assert doc['case']==source.files.sha(source.HERE/f'CASE_{i}.json') and doc['source']==RETAIL and doc['status']=='settled'
    lethal=doc.get('began_with_lethal',path.name=='CAUSAL_FUNGI.json');e,s,f=source.old.hand.replay(edition,c['job'],c['prefix'][:-2 if lethal else -1]);names=e._source._backend.CARD_IDS;binding={};to_generate=[];shown=[];records=[];errors=0
    last_offer=();last_cmd=None;elapsed=[]
    for k,r in enumerate(doc['rows']):
        cmd=r['command'];w=r['witness']
        clock=f.spore_clock
        if clock and not clock.settled and not w['enemies'][clock.slot]['powers']:
            before=f;f=source.old.hand.step(s,f,223)
            assert session.spores.delta(before,f) and not edition.checks.audit_transition(before,223,f)
            elapsed.append(dict(before_command=k,slot=clock.slot,source='initial stationary body' if k==0 else 'original corpse powers expired between inputs'))
        v=f.state.vector;rights=source.old.hand.legal(f);ui=r['screen'];menu=r['menu']
        assert f.policy_mask==f.supported_actions and not f.action_gaps and not edition.checks.audit_frame(f),(i,cmd,f.page,f.action_gaps)
        assert s.real_action_mask(frame_id=f.frame_id)==f.policy_mask and tuple(w[x] for x in ('hp','max_hp','block','energy'))==(v[0],v[1],v[900],v[901])
        assert [source.old.POTIONS.get(z,'Potion Slot') for z in v[17:19]]==w['belt']
        now=physical(e);assert list(map(int,w['potion_rng']))==list(potion_rng().stream(e._source._env))
        for kind in ('card','shuffle'):assert list(map(int,w[kind+'_rng']))==[int(z) for z in now[kind]],(i,cmd,kind,w[kind+'_rng'],now[kind])
        rows=source.old.snapshot(e,f)['rows']['rows'];assert len(rows)==len(w['enemies'])
        ids={'SPIKE_SLIME_S':'SpikeSlime_S','ACID_SLIME_S':'AcidSlime_S','SPIKE_SLIME_M':'SpikeSlime_M','FUNGI_BEAST':'FungiBeast'}
        power={'WEAK':'Weakened','SPORE_CLOUD':'Spore Cloud','CURL_UP':'Curl Up','STRENGTH':'Strength'}
        for j,(z,real) in enumerate(zip(rows,w['enemies'])):
            n=993+52*j;assert (real['id'],real['hp'],real['block'],real['gone'])==(ids[z['id']],v[n+1],v[n+3],not v[n+6])
            if real['gone'] and not real['powers']:
                assert not any(v[n+10:n+52]),(i,cmd,j,'dead visible powers',v[n+10:n+52],z)
            else:assert {power[k]:amount for k,amount in z['powers'].items()}==real['powers'],(i,cmd,j,z,real)
        expected_player={k:v0 for k,v0 in w['powers'].items() if v0}
        player=source.old.snapshot(e,f)['player'];native={'status_energized':'Energized','status_vulnerable':'Vulnerable'}
        assert {native[k]:z for k,z in player.items() if k.startswith('status_') and z}==expected_player,(i,cmd,expected_player,player)
        hand,discard,draw=cards(e)[:3];selected=()
        if ui=='HAND_SELECT':
            order=e._raw.hand_order;selected=tuple(hand[j] for j in order.selected);hand=tuple(hand[j] for j in order.remaining)
            assert ('confirm' in r['rights'])==(172 in rights)
            assert set(range(110,110+len(hand)))=={a for a in rights if 110<=a<170}
        closed_widget=[]
        if ui!='HAND_SELECT' and w['selected']:
            prior=doc['rows'][k-1]
            assert k and last_cmd=='confirm' and prior['screen']=='HAND_SELECT' and prior['witness']['selected']==w['selected']
            # The closed screen still holds read-only Java references to the exact cards that now reside in discard.
            assert w['discard'][-len(w['selected']):]==w['selected']
            selected=discard[-len(w['selected']):]
            closed_widget=[binding[c[0]] for c in w['selected']]
            assert closed_widget==[s[1] for s in selected] and not e._raw.hand_order.active
        piles=[('hand',hand),('selected',selected),('discard',discard),('draw',draw),('exhaust',physical_exhaust().exhaust(e._source._env))]
        for kind,pile in piles:
            actual=w[kind]
            if k:
                for sim,ret in zip(pile,actual):
                    if ret[0] in binding:continue
                    assert ret[1] in to_generate and sim[1] not in binding.values() and ret[0] not in {x[0] for item in shown for x in item}
                    assert names[sim[0]-1]==ret[1];binding[ret[0]]=sim[1];to_generate.remove(ret[1])
            bind_cards(binding,pile,actual,names,k==0)
        if ui=='CARD_REWARD':
            offer=tuple((z['uuid'],z['id'],z['cost']) for z in menu['cards'])
            assert [z[1] for z in offer]==[names[int(item['parameters'][0])-1] for item in e._raw.choice_metadata['choices'] if item['kind_name']=='CARD']
            if last_offer and last_cmd and (last_cmd.startswith(('potion','reject'))):assert offer==last_offer
            if offer not in shown:shown.append(offer)
            last_offer=offer
            expected={110,111,112}|({177} if menu['skip_available'] else set())
            assert menu['skip_available']==('skip' in r['rights'])
            for slot,(_,use,drop,target) in enumerate(r['inventory']):
                assert not target
                if use:expected.add(70+slot)
                if drop:expected.add(105+slot)
            if f.spore_clock and not f.spore_clock.settled and v[905]==1:expected.add(223)
            assert set(rights)==expected,(i,cmd,rights,expected)
            q=[int(x) for x in v[session.START:session.START+50] if x];real_queue=[a[0] for a in w['queue']]
            actual_bottle=next((source.old.POTIONS.get(z) for z in c['after']['belt'][:2] if z),None)
            assert len(q)==len(real_queue) and (not q or real_queue==[{'ColorlessPotion':'DiscoveryAction','GamblersBrew':'GamblingChipAction'}[actual_bottle]]),(i,cmd,q,real_queue)
        records.append(dict(action=cmd,page=f.page,screen=ui,rights=rights,visible_effects=list(v[session.START:session.START+50]) if w['queue'] else [],actual_queue=w['queue'],closed_widget_references=closed_widget,card_rng=w['card_rng']))
        last_cmd=cmd
        if cmd=='stop':break
        if cmd=='hold':
            assert f.spore_clock and not f.spore_clock.settled and (223 in rights)==(ui=='NONE')
            continue
        if cmd.startswith('offer '):
            idx=int(cmd.split()[1]);a=110+idx;to_generate.append(last_offer[idx][1])
        elif cmd=='primary':
            assert lethal;a=c['prefix'][-1]
        elif cmd.startswith('play '):
            a=c['prefix'][-2];assert lethal and fixture.exits.command(a)==cmd
        elif cmd=='skipoffer':a=177
        elif cmd in ('confirm','undo'):a=172 if cmd=='confirm' else 179
        elif cmd.startswith('choose '):a=110+int(cmd.split()[1])
        elif cmd.startswith('reject '):
            a=70+int(cmd.split()[-1]);assert a not in rights
            try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
            except (RuntimeError,ValueError):errors+=1
            else:raise AssertionError('Unavailable potion was drunk')
            continue
        else:a=(70 if cmd.split()[1]=='use' else 105)+int(cmd.split()[2])
        b=f;f=source.old.hand.step(s,f,a);assert not edition.checks.audit_transition(b,a,f),(i,cmd,edition.checks.audit_transition(b,a,f))
    assert not to_generate and errors==len(doc['errors'])
    sig=edition.interface_signature().state_sha256;d=source.HERE/'replays'/sig;d.mkdir(parents=True,exist_ok=True)
    source.files.write(d/('PAIR_'+path.name),dict(original=source.files.sha(path),signature=sig,records=records,offered=shown,instances=binding,elapsed=elapsed));print(path.name,'OK',flush=True)
if __name__=='__main__':
    import sys,traceback
    failed=[]
    for p in sorted(source.HERE.glob(sys.argv[1] if sys.argv[1:] else 'RETAIL_*.json')):
        try:one(p)
        except Exception:failed.append((p.name,traceback.format_exc()));print(p.name,failed[-1][1].splitlines()[-1][:390],flush=True)
    if failed:print(failed);raise SystemExit(1)
