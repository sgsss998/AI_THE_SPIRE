from . import capture,edition,session
from ..following_combat.capture import replay,step,legal
from ..registered_looter_bowl.paired import translate
from ..bowl_doll_followups.source import POTIONS,deck


def run(name):
    io=capture.io;p=capture.HERE;c=io.read(p/'CASE.json');original=io.read(p/('ORIGINAL_'+name+'.json'))
    assert original['source']==io.sha(p/'CASE.json') and original['pockets']==c['purse_source'][3] and original['victim']==1
    gen=original['generated']
    for k in ('treasure','potion','card'):assert list(map(int,gen[k]))==c['post'][k],(name,k,gen[k],c['post'][k])
    assert all(gen[k]==c['post'][k] for k in ('rarity','potion_chance'))
    e,s,f=replay(edition,c['job'],c['prefix']);names=e._source._backend.CARD_IDS;results=[]
    for j,row in enumerate(original['rows']):
        v=f.state.vector;b=e._raw.raw_base;options=legal(f)
        assert list(v[:4])==[row[k] for k in ('hp','max_hp','gold','floor')]
        assert [[names[k-1],u] for k,u in deck(b)]==[v[:2] for v in row['deck']]
        assert [POTIONS.get(n,'Potion Slot') for n in b[17:17+int(b[16])]]==[x[0] for x in row['belt']]
        recorded=dict(page=f.page,raw_options=options,original=row['options'],resources=list(v[:4]));results.append(recorded)
        if j==len(original['rows'])-1:
            assert row['screen']=='MAP' and int(b[6])==5;break
        assert row['screen']==f.page and not f.action_gaps and f.policy_mask==f.supported_actions
        owner=e._inner.delegate._reward;assert type(owner) is session.TwoPurses
        choices=translate(f,owner,names)
        if f.page=='CARD_REWARD':
            assert [k for k,_ in choices]==[c[0].lower() for c in row['cards']]+['bowl'] and row['bowl'] and row['skip']
            assert [[names[int(r[1])-1],r[2]] for r in owner.rows if r[0]==1]==[a[:2] for a in row['cards']]
        else:
            assert [k for k,_ in choices]==row['options']
            wallets=[(q['reward_type'],q['gold']) for q in row['rewards'] if q['reward_type'] in ('GOLD','STOLEN_GOLD')]
            assert [('STOLEN_GOLD' if typ else 'GOLD',amount) for amount,typ in owner.amounts.gold]==wallets
        rights={a for k,a in choices}|{177 if f.page=='CARD_REWARD' else 171}|{105+i for i,r in enumerate(row['belt']) if r[2]}
        assert set(options)==rights and not any(x[1] for x in row['belt']),(name,j,options,rights,row['belt'])
        cmd=row['cmd'];recorded['cmd']=cmd
        if cmd.startswith('potion use'):
            assert any(k['at']==j for k in original['errors']);continue
        act=choices[int(cmd.split()[1])][1] if cmd.startswith('choose ') else {'skip':177,'proceed':171,'potion discard 0':105}[cmd]
        assert act in options;recorded['action']=act;f=step(s,f,act)
    io.write(p/('PAIRED_'+name+'.json'),dict(signature=edition.interface_signature().state_sha256,original=io.sha(p/('ORIGINAL_'+name+'.json')),
        rows=results,streams='word-for-word match'))


if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or ('bowl','card','pass'):run(name)
