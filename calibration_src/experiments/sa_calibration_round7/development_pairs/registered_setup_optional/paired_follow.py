"""Compare actual alternate discard choices on the three continuation cards to their original UUIDs."""
from . import paired,source,edition,session
from ..fixed_hand_bottles.session import reader
from ...background_native.offscreen_probe import RETAIL

def run(name):
    tag={'dagger':'','acro':'_ACROBATICS','survivor':'_SURVIVOR'}[name]
    real=source.campaign.read(source.HERE/('RETAIL_FOLLOW_738'+tag+'.json'))
    inp=source.campaign.read(source.HERE/('FOLLOW_738'+tag+'.json'))
    assert real['source']==RETAIL and len(real['rows'])==6
    e,s,f=source.replay(edition,inp['job'],inp['prefix'][:-1])
    cards=e._source._backend.CARD_IDS;lookup={};checks=[]
    for k,r in enumerate(real['rows']):
        w=r['witness'];ui=r['screen'];cmd=r['command'];v=f.state.vector;rights=source.legal(f)
        hand,discard,draw=session.cards(e)[:3];exhaust=tuple(tuple(c) for c in reader().exhaust(e._source._env))
        selection=()
        if ui=='HAND_SELECT':
            layout=e._raw.hand_order;assert layout.active
            selection=tuple(hand[pos] for pos in layout.selected);hand=tuple(hand[pos] for pos in layout.remaining)
            assert r['menu']['max_cards']==1 and not r['menu']['can_pick_zero']
            assert (172 in rights)==('confirm' in r['rights'])==bool(selection)
            paired.bind_cards(lookup,selection,w['selected'],cards,False)
        for key,stack in [('hand',hand),('discard',discard),('draw',draw),('exhaust',exhaust)]:
            paired.bind_cards(lookup,stack,w[key],cards,k==0)
        assert (r['hp'],r['gold'],r['player']['block'],r['player']['energy'])==(v[0],v[2],v[900],v[901])
        m=r['actors'][1];assert (m['current_hp'],m['max_hp'],m['block'])==tuple(v[1046:1049])
        if cmd=='stop':a=None
        elif cmd.startswith('play'):a=inp['prefix'][-1]
        elif cmd=='confirm':a=172
        elif cmd=='undo':a=179
        else:a=110+int(cmd.split()[1])
        checks.append(dict(command=cmd,action=a,supported=rights,screen=ui,selected=[c[1] for c in selection],
                           hand_order=[c[1] for c in hand],discard_order=[c[1] for c in discard]))
        if a is not None:
            assert a in rights
            old=f;f=source.step(s,f,a);assert not edition.checks.audit_transition(old,a,f)
    source.campaign.write(source.HERE/('PAIRED_FOLLOW_738'+tag+'.json'),dict(signature=edition.interface_signature().state_sha256,
        source=source.campaign.sha(source.HERE/('RETAIL_FOLLOW_738'+tag+'.json')),checks=checks,object_ids=lookup))
    print(name,len(checks),flush=True)
if __name__=='__main__':
    for key in ('dagger','acro','survivor'):run(key)
