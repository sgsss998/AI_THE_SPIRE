"""Compare each real choice and the results with a fresh replay of the retained process state."""
import json
from ...background_native.offscreen_probe import RETAIL
from ...event_results.session import deck,relics
from ...shop_range.audit import REL
from ..discovery_mechanics.compare_bowl import norm
from ..elite_modifiers.paired_orders import POTIONS
from ..elite_modifiers.verify import NATIVE_IDS
from . import edition, original, extra_original, source

PLANS={**original.PLANS,**extra_original.PLANS}
LABELS={2:'relic',4:'gold',5:'sapphire_key',14:'bowl',15:'card'}


def measure(e,f):
    v=f.state.vector;ids=e._source._backend.CARD_IDS;buttons=source.legal(f)
    options=[];cards=[];selector=[]
    for a in buttons:
        if not 110<=a<170:continue
        kind,item,up,group,flags,legal=v[322+6*(a-110):328+6*(a-110)]
        if kind==1:
            name=ids[int(item)-1];cards.append([name,int(up)]);options.append(norm(name)+'+'*int(up))
        else:
            options.append(LABELS[int(kind)])
        selector.append(a)
    return dict(floor=int(v[3]),screen=f.page,hp=[int(x) for x in v[:3]],options=options,chooser=selector,
                cards=cards,deck=[[ids[int(w)-1],int(u)] for w,u in deck(v)],
                relics=[norm(NATIVE_IDS.get(REL[int(k)],REL[int(k)])) for k,n in relics(v)],
                belt=[POTIONS.get(int(w),'Potion Slot') for w in v[17:17+int(v[16])]],keys=list(map(bool,v[12:15])),
                buttons=buttons,gaps=f.action_gaps,complete=f.policy_mask==f.supported_actions)


def compare(state,native):
    actual=dict(floor=native['floor'],screen=native['screen'],hp=[native['hp'],native['max_hp'],native['gold']],
        options=[norm(n)+'+'*n.count('+') for n in native['options']] if native['screen']=='CARD_REWARD' else native['options'],
        cards=native['cards'],deck=native['deck'],relics=[norm(r) for r in native['relics']],belt=native['belt'])
    if native.get('keys') is not None:actual['keys']=native['keys']
    for field,value in actual.items():
        if state[field]!=value:raise ValueError((field,value,state[field]))
    if not state['complete'] or state['gaps']:raise ValueError(('missing controls',state['gaps']))
    if (171 in state['buttons'])!=('proceed' in native['commands']) or (177 in state['buttons'])!=('skip' in native['commands']):
        raise ValueError(('proceed/return',state['buttons'],native['commands']))
    if 'belt_permissions' in native:
        ids={a for a in state['buttons'] if 70<=a<110}
        wanted={base+i for i,(_,use,discard) in enumerate(native['belt_permissions'])
                for base,test in ((70,use),(105,discard)) if test}
        if ids!=wanted:raise ValueError(('bottles',ids,wanted))


def run(name,runtime=edition):
    index,plan=PLANS[name];path=source.HERE/f'ORIGINAL_{name}.json'
    trial=source.campaign.read(path)
    fixture=original.chest_fixture.HERE/'RelicOffer.java' if index==5783 else original.elite_fixture.HERE/'FixtureInventory.java'
    peer=source.HERE/('settled_key_peer.py' if name=='cash_key_settled' else 'peer.py') if name in extra_original.PLANS else original.elite_fixture.HERE/'peer.py'
    assert (trial['source'],trial['job'],trial['fixture_sources'][fixture.name],trial['peer_sha256'])==(
        RETAIL,source.source(index)[0],source.campaign.sha(fixture),source.campaign.sha(peer))
    assert trial['plan']==plan and len(trial['rows'])==len(plan)+1
    e,s,f=source.at(index,runtime);rows=[]
    for i,r in enumerate(trial['rows']):
        state=measure(e,f)
        try:compare(state,r)
        except ValueError as ex:raise ValueError((name,i,ex.args)) from ex
        rows.append(state)
        if r.get('sent'):
            physical=int(r['sent'].split()[1]);assert r['options'][physical]==r['selected']
            a=state['chooser'][physical]
            prev=f; f=source.step(s,f,a)
            assert not runtime.checks.audit_frame(f) and not runtime.checks.audit_transition(prev,a,f)
    return dict(name=name,original=source.campaign.sha(path),checked=rows)


def main():
    import sys
    labels=sys.argv[1:] or PLANS
    data=[]
    for name in labels:
        record=run(name);data.append(record);print(name,len(record['checked']),flush=True)
    if len(data)==len(PLANS):
        source.campaign.write(source.HERE/'PAIRED.json',dict(edition=edition.interface_signature().metadata(),retail=RETAIL,
            branches=len(data),states=sum(len(r['checked']) for r in data),records=data))
if __name__=='__main__':main()
