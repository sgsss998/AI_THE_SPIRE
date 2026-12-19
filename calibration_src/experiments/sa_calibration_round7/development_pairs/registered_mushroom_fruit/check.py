"""Verify the player's three choices and both potion outcomes before the three-fungus fight."""
from copy import deepcopy
from . import native,channels
from ..registered_round20_effects import review as powers
from ..registered_looter_terminal.audit import RETAIL,read_packed

def branch(item,actual,journal):
    name=item['choice'];assert name in ('use','discard') and actual['choice']==name
    assert actual['source']==RETAIL and actual['journal']==journal and actual['prefix']==97 and actual['status']=='settled'
    states=[s['game_state'] for s in actual['states']];a,b,c=states;mods=item['rows']
    assert len(states)==len(mods)==3 and [s['screen_type'] for s in states]==['EVENT','EVENT','NONE']
    for evt in (a,b):
        assert evt['screen_state']['event_id']=='Mushrooms'
        opts=evt['screen_state']['options'];assert len(opts)==1 and opts[0]['label']=='Fight' and not opts[0]['disabled']
    bottle=a['potions'][0]
    assert bottle['id']=='Fruit Juice' and bottle['can_use'] and bottle['can_discard'] and not bottle['requires_target']
    assert [p['id'] for p in a['potions']]==['Fruit Juice','Potion Slot']
    assert all([p['id'] for p in s['potions']]==['Potion Slot','Potion Slot'] for s in (b,c))
    assert (a['current_hp'],a['max_hp'])==(59,66)
    effect=5 if name=='use' else 0
    for i,(orig,mod) in enumerate(zip(states,mods,strict=True)):
        assert orig['floor']==mod['floor']==7 and orig['gold']==mod['gold']==146
        assert orig['current_hp']==mod['hp']==59+(effect if i else 0)
        assert orig['max_hp']==mod['maximum']==66+(effect if i else 0)
        assert mod['offered'] and not mod['gaps']
    assert mods[0]['legal']==[70,105,110] and mods[1]['legal']==[110]
    assert mods[0]['rng']==mods[1]['rng']==mods[2]['rng'] and mods[0]['cards']==mods[1]['cards']==mods[2]['cards']
    assert mods[1]['steps']==mods[0]['steps']+1 and mods[2]['steps']==mods[1]['steps']
    names=item['names'];observed={}
    for actual_key,expected in zip(('hand','discard_pile','draw_pile'),mods[2]['cards'][:3],strict=True):
        pile=c['combat_state'][actual_key];assert len(pile)==len(expected)
        for x,y in zip(pile,expected,strict=True):
            assert x['id']==names[str(y[0])] and x['upgrades']==y[2] and x['uuid'] not in observed
            observed[x['uuid']]=y[1]
    assert len(observed)==len(set(observed.values()))
    actors=c['combat_state']['monsters']
    assert len(actors)==3 and all(m['id']=='FungiBeast' and m['current_hp']>0 and not m['is_gone'] for m in actors)
    frames=actual['phases']
    before=[r for r in frames if r['room']=='EVENT' and r['belt'][0]['id']=='Fruit Juice']
    after=[r for r in frames if r['room']=='EVENT' and r['belt'][0]['id']=='Potion Slot' and r['max']==66+effect]
    assert before and after and before[-1]['event']==after[0]['event']=='com.megacrit.cardcrawl.events.exordium.Mushrooms'
    first=before[-1];last=after[0]
    assert first['belt'][0]['class']=='com.megacrit.cardcrawl.potions.FruitJuice' and last['belt'][0]['class'].endswith('.PotionSlot')
    assert first['belt'][0]['object']!=last['belt'][0]['object'] and first['belt'][1]==last['belt'][1]
    streams=('card','ai','shuffle','misc','hp_rng')
    assert all(first[k]==last[k] for k in streams)
    combat=[r for r in frames if r['room']=='COMBAT' and r['hp']==59+effect and r['max']==66+effect]
    assert any(all(list(map(int,r[k]))==mods[2]['rng'][k] for k in ('card','ai','shuffle')) for r in combat)
    return dict(choice=name,before=[59,66],after=[b['current_hp'],b['max_hp']],combat=[c['current_hp'],c['max_hp']],
                physical_potion=first['belt'][0]['object'],next_potion=last['belt'][0]['object'],
                card_objects=len(observed),unchanged_event_streams=list(streams),fight_roster=[m['current_hp'] for m in actors])

def run():
    from . import candidate
    h=native.HERE;db=native.old.previous.campaign.files;sig=candidate.interface_signature().state_sha256
    f=h/'originals/20.json.gz';report=read_packed(f);prior=h.parent/'registered_round20_effects'
    old=read_packed(prior/'originals/20.json.gz');proof=db.read(prior/'AUDIT.json');model=db.read(h/'MODEL.json')
    assert model['signature']==sig==report['signature']['state_sha256']
    assert proof['signature']==old['signature']['state_sha256'] and proof['full']==db.sha(prior/'originals/20.json.gz')
    assert report['journal_sha256']==old['journal_sha256']==db.sha(native.old.archive(20)/'ACTIONS.jsonl')
    assert report['checked_original_inputs']==report['original_inputs']==131 and report['field_group_checks']==2491 and not report['timer_mismatches']
    assert report['raw_exact_differences']==old['raw_exact_differences'] and report['terminal_pairs']==old['terminal_pairs']
    assert len(report['raw_exact_differences'])==4
    def consume(result):
        reviewed=powers.review(result,native.old.archive(20),proof['no_draw'])
        resolved=[dict(x,kind='state') for x in reviewed['verified']]
        return reviewed,channels.summarize(result,reviewed['remaining'],resolved)
    previous,before=consume(old);judged,now=consume(report)
    assert before['remaining']==dict(state=0,actions=1,other=0) and now['remaining']==dict(state=0,actions=0,other=0)
    assert not before['all_checks_pass'] and now['all_checks_pass'] and judged['passing_in_measured_scope']
    # Dropping an outstanding right from the total must itself fail the audit.
    try:channels.summarize(old,[],[dict(x,kind='state') for x in previous['verified']])
    except ValueError:pass
    else:raise AssertionError('Ignoring an unavailable action passed the global gate')
    row=report['rows'][97];assert row['page']=='MUSHROOMS_FIGHT_CONFIRM' and row['offered']==row['retail_legal']==[70,105,110]
    assert row['action_review']['declared_complete'] and not row['action_review']['missing']
    branches=[];files={}
    for r in model['branches']:
        p=h/f"ORIGINAL_{r['choice']}.json.gz";files[p.name]=db.sha(p);raw=read_packed(p)
        branches.append(branch(r,raw,report['journal_sha256']))
        corrupt=deepcopy(r);corrupt['rows'][0]['legal'].remove(70)
        try:branch(corrupt,raw,report['journal_sha256'])
        except AssertionError:pass
        else:raise AssertionError('Missing drink choice passed')
    assert len(branches)==2 and branches[0]['fight_roster']==branches[1]['fight_roster']
    db.write(h/'REVIEWED.json',judged)
    db.write(h/'AUDIT.json',dict(signature=sig,seed=report['seed'],inputs=131,groups=2491,
        channels_before=before,channels_after=now,branches=branches,model=db.sha(h/'MODEL.json'),originals=files,
        source=db.sha(native.old.archive(20)/'ACTIONS.jsonl'),replay=db.sha(f),prior_proof=db.sha(prior/'AUDIT.json'),
        reviewed=db.sha(h/'REVIEWED.json'),terminal=report['terminal_pairs'][0]))
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file()
                             and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,now['remaining'],report['checked_original_inputs'],flush=True)
if __name__=='__main__':run()
