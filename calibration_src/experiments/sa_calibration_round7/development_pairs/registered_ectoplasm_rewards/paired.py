from . import capture,edition,session
from ..registered_looter_bowl import capture as lookup
from ..following_combat.capture import replay,step,legal


def run(name):
    p=capture.HERE;io=capture.io;c=io.read(p/'CASE.json');file=p/('ORIGINAL_'+name+'.json');orig=io.read(file)
    assert orig['source']==io.sha(p/'CASE.json') and name!='without_ectoplasm'
    e,s,f=replay(edition,c['job'],c['prefix']);names=e._source._backend.CARD_IDS;out=[]
    for j,r in enumerate(orig['rows']):
        v=f.state.vector;b=e._raw.raw_base;actions=legal(f)
        assert list(v[:4])==[r[k] for k in ('hp','max_hp','gold','floor')]
        assert [lookup.POTIONS.get(n,'Potion Slot') for n in b[17:17+int(b[16])]]==[z[0] for z in r['belt']]
        assert [[names[k-1],u] for k,u in lookup.deck(b)]==[z[:2] for z in r['deck']]
        native_held={'SneckoSkull':'Snake Skull','CallingBell':'Calling Bell','TinyChest':'Tiny Chest','SingingBowl':'Singing Bowl','IncenseBurner':'Incense Burner','Ectoplasm':'Ectoplasm'}
        assert [[native_held[capture.relic_class(k)],n-1] for k,n in lookup.relics(b)]==r['relics']
        assert list(map(bool,v[12:15]))==r['keys']
        out.append(dict(frame=j,page=f.page,actions=actions,resources=list(v[:4])))
        if 'label' not in r:assert r['screen']=='MAP' and v[6]==5;break
        o=e._inner.delegate._reward
        assert type(o) is session.EnergyBowl and f.page==r['screen'] and not f.action_gaps and f.policy_mask==f.supported_actions
        items=[]
        for aid,(op,slot) in sorted(o.choices.items()):
            if not 110<=aid<170:continue
            label=names[int(o.rows[slot][1])-1].lower() if op=='card' else {'gold':'gold','open':'card','potion':'potion','bowl':'bowl'}[op]
            items.append((label,aid))
        expected=[z[0].lower() for z in r['cards']]+['bowl'] if f.page=='CARD_REWARD' else r['options']
        assert [label for label,_ in items]==expected and (f.page!='CARD_REWARD' or r['bowl'] and r['skip'])
        if f.page=='CARD_REWARD':
            assert [[names[int(rr[1])-1],rr[2]] for rr in o.rows if rr[0]==1]==[t[:2] for t in r['cards']]
        else:
            assert [int(rr[1]) for rr in o.rows if rr[0]==4]==[t['gold'] for t in r['rewards'] if t['reward_type']=='GOLD']
            assert [lookup.POTIONS[int(rr[1])] for rr in o.rows if rr[0]==3]==[t['potion']['id'] for t in r['rewards'] if t['reward_type']=='POTION']
        expected_actions={aid for _,aid in items}|{177 if f.page=='CARD_REWARD' else 171}|{105+j for j,t in enumerate(r['belt']) if t[2]}
        assert set(actions)==expected_actions and not any(t[1] for t in r['belt'])
        cmd=r['cmd'];out[-1]['original_command']=cmd
        if cmd.startswith('potion use'):
            assert any(err['at']==j for err in orig['errors']);continue
        act=items[int(cmd.split()[1])][1] if cmd.startswith('choose ') else {'skip':177,'potion discard 0':105,'proceed':171}[cmd]
        assert act in actions;out[-1]['action']=act;f=step(s,f,act)
    io.write(p/('PAIRED_'+name+'.json'),dict(signature=edition.interface_signature().state_sha256,original=io.sha(file),states=out))


if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:run(tag)
