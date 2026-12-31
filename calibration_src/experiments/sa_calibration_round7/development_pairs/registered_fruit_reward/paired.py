from . import source,edition,session
from ..following_combat.capture import replay,step,legal


def run(tag):
    io=source.io;p=source.HERE;c=io.read(p/'CASE.json');gen=io.read(p/'GENERATION.json');file=p/('ORIGINAL_'+tag+'.json');r=io.read(file)
    assert r['source']==io.sha(p/'GENERATION.json') and len(r['rows'])==len(r['plan'])+1
    env,ss,f=replay(edition,c['job'],c['prefix'][:gen['root_action']]);ids=env._source._backend.CARD_IDS;paired=[]
    for n,row in enumerate(r['rows']):
        v=f.state.vector;b=env._raw.raw_base
        assert list(v[:4])==[row[k] for k in ('hp','max_hp','gold','floor')] and list(map(bool,v[12:15]))==row['keys']
        assert [[ids[k-1],u] for k,u in source.assets.deck(b)]==[c[:2] for c in row['deck']]
        assert [source.assets.POTIONS.get(k,'Potion Slot') for k in b[17:17+int(b[16])]]==[c[0] for c in row['belt']]
        names={'RunicDome':'Runic Dome','CentennialPuzzle':'Centennial Puzzle','CallingBell':'Calling Bell','Boot':'Boot','Pear':'Pear','Turnip':'Turnip','SingingBowl':'Singing Bowl'}
        assert [[names[source.relic_class(k)],u-1] for k,u in source.assets.relics(b)]==row['relics']
        record=dict(screen=row['screen'],page=f.page,resources=list(v[:4]),controls=legal(f),belt=row['belt']);paired.append(record)
        if 'label' not in row:
            assert v[6]==5 and row['screen']=='MAP';break
        h=env._inner.delegate._reward;assert f.page==row['screen'] and f.policy_mask==f.supported_actions and not f.action_gaps
        opts=[]
        for aid,(name,slot) in sorted(h.choices.items()):
            if 110<=aid<170:
                label=ids[int(h.rows[slot][1])-1].lower() if name=='card' else {'gold':'gold','potion':'potion','open':'card','bowl':'bowl'}[name]
                opts.append((label,aid))
        if f.page=='CARD_REWARD':
            assert [k for k,a in opts]==[c[0].lower() for c in row['cards']]+['bowl'] and row['skip'] and row['bowl']
            assert [[ids[int(card[1])-1],card[2]] for card in h.rows if card[0]==1]==[c[:2] for c in row['cards']]
        else:assert [k for k,a in opts]==row['options']
        expected={a for k,a in opts}|{177 if f.page=='CARD_REWARD' else 171}|{70+j for j,pt in enumerate(row['belt']) if pt[1]}|{105+j for j,pt in enumerate(row['belt']) if pt[2]}
        assert set(legal(f))==expected,(n,legal(f),expected)
        cmd=row['cmd'];record['cmd']=cmd
        act=opts[int(cmd.split()[1])][1] if cmd.startswith('choose ') else {'proceed':171,'potion use 0':70,'potion discard 0':105}[cmd]
        assert act in legal(f);record['action']=act;f=step(ss,f,act)
    io.write(p/('PAIRED_'+tag+'.json'),dict(signature=edition.interface_signature().state_sha256,source=io.sha(file),rows=paired))


if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:run(tag)
