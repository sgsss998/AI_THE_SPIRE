"""Compare original item identity, ordering, belt rights and ownership at every settled reward input."""
from experiments.common_relic193.pools import core_pools
from ...background_native.offscreen_probe import RETAIL
from ..discovery_mechanics.compare_bowl import norm
from . import edition,original,source

RELIC=core_pools()[0]
def native_relic(w):
    return RELIC[source.REL[int(w)]]

def model(e,f):
    v=f.state.vector; ids=e._source._backend.CARD_IDS
    buttons=source.legal(f)
    relics=[]
    for item,count in source.relics(v):
        name=native_relic(item)
        # Retail sets the exhausted Matryoshka to -2. Its sole inactive wire value is 0.
        relics.append([name,-2 if name=='Matryoshka' and not count else int(count)-1])
    map_page=int(v[6])==5
    out=dict(screen='MAP' if map_page else f.page,stats=list(map(int,v[:4])),keys=list(map(bool,v[12:15])),
             deck=[[ids[k-1],u] for k,u in source.deck(v)],held=relics,
             slots=[source.POTIONS.get(int(w),'Potion Slot') for w in v[17:17+int(v[16])]])
    if map_page:return out
    assert not f.action_gaps and f.policy_mask==f.supported_actions,('partial',f.action_gaps,buttons)
    out['belt_legal']=[[70+i in buttons,105+i in buttons] for i in range(len(out['slots']))]
    options=[];rewards=[];cards=[];mapping=[]
    for a in buttons:
        if not 110<=a<170:continue
        k,val,meta,g,flags,on=map(int,v[322+6*(a-110):328+6*(a-110)])
        assert not flags and on
        if k==1:
            card=ids[val-1];cards.append([card,meta]);label=norm(card)+'+'*meta
        elif k==14:label='bowl'
        else:
            label={2:'relic',3:'potion',4:'gold',5:'sapphire_key',15:'card'}[k]
            item=native_relic(val) if k==2 else source.POTIONS[val] if k==3 else val if k==4 else native_relic(meta) if k==5 else None
            rewards.append([label,item])
        options.append(label);mapping.append(a)
    out.update(options=options,rewards=rewards,cards=cards,controls=mapping,proceed=171 in buttons,back=177 in buttons,bowl='bowl' in options)
    expected=set(mapping)|({171} if out['proceed'] else set())|({177} if out['back'] else set())
    for i,(use,discard) in enumerate(out['belt_legal']):
        if use:expected.add(70+i)
        if discard:expected.add(105+i)
    assert set(buttons)==expected,('unaccounted control',buttons,expected)
    return out

def retail(row):
    screen=row['screen']
    out=dict(screen=screen,stats=[row[k] for k in ('hp','max_hp','gold','floor')],keys=row['keys'],
             deck=[c[:2] for c in row['deck']],held=row['relics'],slots=[p[0] for p in row['belt']])
    if screen=='MAP':return out
    result=[]
    for r in row['rewards'] or []:
        k=r['reward_type'].lower()
        item=r['relic']['id'] if k=='relic' else r['potion']['id'] if k=='potion' else r['gold'] if k=='gold' else r['link']['id'] if k=='sapphire_key' else None
        result.append([k,item])
    opts=[norm(c)+'+'*c.count('+') for c in row['options']] if screen=='CARD_REWARD' else row['options']
    out.update(options=opts,rewards=result,cards=[c[:2] for c in row['cards']],belt_legal=[p[1:] for p in row['belt']],
               proceed='proceed' in row['commands'],back='skip' in row['commands'],bowl=bool(row['bowl']))
    return out

def compare(game,observed):
    for k,v in observed.items():
        if game.get(k)!=v:raise ValueError((k,game.get(k),v))

def compare_open(trace):
    after=source.campaign.read(source.HERE/'CHEST_POSITION.json')['after']
    assert trace['doll']==-2
    for k in ('common','uncommon','rare'):assert trace[k]==after['pools'][k],k
    for k in ('relic','treasure'):assert list(map(int,trace[k]))==after[k],k

def run(label,runtime=edition):
    i,plan=original.PLANS[label];p=source.HERE/f'RETAIL_{label}.json'
    record=source.campaign.read(p);case=source.campaign.read(source.HERE/f'CASE_{i}.json')
    assert record['source']==RETAIL and record['seed']==case['job']['seed'] and record['status']=='settled' and record['plan']==plan
    assert record['case']==source.campaign.sha(source.HERE/f'CASE_{i}.json') and record['physical_start']==case['packet']
    assert record['peer']==source.campaign.sha(source.HERE/'peer.py') and record['fixture_sources']['RecoveredOffer.java']==source.campaign.sha(source.HERE/'RecoveredOffer.java')
    if i==7039:compare_open(record['chest_trace'])
    e,s,f=source.at(i,runtime);log=[];errors={r['at']:r['error'] for r in record['errors']}
    assert set(errors)=={j for j,a in enumerate(plan) if a.startswith('try')}
    for j,row in enumerate(record['rows']):
        action=row.get('label');game=model(e,f);actual=retail(row)
        try:compare(game,actual)
        except ValueError as ex:raise ValueError((label,j,action,*ex.args)) from ex
        if j:
            prev=record['rows'][j-1]['deck']
            assert row['deck'][:len(prev)]==prev and len(row['deck'])-len(prev)==int(plan[j-1].startswith('take')),('original deck identities',j)
            if plan[j-1].startswith('take'):
                prev_row=record['rows'][j-1];idx=int(prev_row['cmd'].split()[1])
                assert row['deck'][-1]==prev_row['cards'][idx],('selected original card UUID lost',j)
        a=None
        if action is not None:
            assert action==plan[j]
            cmd=row['cmd'].split()
            if cmd[0]=='choose':a=game['controls'][int(cmd[1])]
            elif cmd[0]=='proceed':a=171
            elif cmd[0]=='skip':a=177
            elif cmd[:2]==['potion','discard']:a=105+int(cmd[2])
            elif cmd[:2]==['potion','use']:
                assert j in errors and 'cannot be used' in errors[j] and 70+int(cmd[2]) not in source.legal(f)
            else:raise ValueError(cmd)
        if a is not None:
            prev=f;f=source.step(s,f,a)
            assert not runtime.checks.audit_frame(f) and not runtime.checks.audit_transition(prev,a,f)
        log.append(dict(source_input=action,action=a,fields=list(actual),state=game))
    assert len(log)==len(plan)+1
    return dict(branch=label,seed=record['seed'],original=source.campaign.sha(p),rejections=len(errors),frames=log)

def main(labels):
    reports=[]
    for label in labels:
        reports.append(run(label));print(label,len(reports[-1]['frames']),flush=True)
    if set(labels)==set(original.PLANS):
        source.campaign.write(source.HERE/'PAIRED.json',dict(edition=edition.interface_signature().metadata(),original=RETAIL,branches=reports,
            states=sum(len(r['frames']) for r in reports),confirmed_inputs=sum(len(r['frames'])-1-r['rejections'] for r in reports),
            rejected_drinks=sum(r['rejections'] for r in reports),notes='On MAP only arrival and persistent assets checked; node choices come from the temporary room and have no comparison.'))
if __name__=='__main__':
    import sys
    main(sys.argv[1:] or list(original.PLANS))
