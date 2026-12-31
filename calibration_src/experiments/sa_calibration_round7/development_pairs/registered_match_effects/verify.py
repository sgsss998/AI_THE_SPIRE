"""Check all encoded faces, original inputs, board UUIDs and settlement at every settled original decision."""
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired
from . import source,session,edition,original

def check(i,label):
    h=source.HERE
    case=source.campaign.read(h/f'CASE_{i}.json')
    path=h/f'RETAIL_{i}_{label}.json'
    r=source.campaign.read(path)
    assert r['source']==RETAIL and r['case']==source.campaign.sha(h/f'CASE_{i}.json') and r['peer']==source.campaign.sha(h/'peer.py')
    assert all(digest==source.campaign.sha(h/name) for name,digest in r['fixture_sources'].items())
    rows=r['rows'];errors={x['index']:x['error'] for x in r['errors']}
    assert r['inputs']==list(original.PLANS[i][label]) and set(errors)=={j for j,x in enumerate(r['inputs']) if x.startswith('try')}
    e,s,f=source.replay(edition,case['job'],case['prefix'])
    first_board=next(row['board'] for row in rows if row['board'])
    source_ids=first_board['uuids']
    assert len(set(source_ids))==12 and None not in source_ids and len(set(c[2] for c in rows[0]['deck']))==len(rows[0]['deck'])
    assert [list(pair) for pair in zip(first_board['actual'],first_board['upgrades'])]==case['layout']
    ids=e._source._backend.CARD_IDS
    wires=[number for card,up in case['layout'] for number in (ids.index(card)+1,up)]
    actions=[]
    for j,g in enumerate(rows):
        v=f.state.vector
        assert list(v[3127:3151])==wires and list(v[3127:3151])==list(source.faces(e,f))
        assert list(v[:3])==g['hp']==case['hp']
        assert [[ids[int(k)-1],u] for k,u in session.old.board.deck(v)]==[x[:2] for x in g['deck']]
        assert [[paired.native_relic(k),n-1] for k,n in source.pos.relics(v)]==g['relics']
        assert [paired.source.POTIONS.get(int(w),'Potion Slot') for w in v[17:17+int(v[16])]]==[x[0] for x in g['belt']]
        rights={70+k for k,(_,usable,_) in enumerate(g['belt']) if usable}|{105+k for k,(_,_,drop) in enumerate(g['belt']) if drop}
        if g['board'] is None:
            assert g['options']==(['continue'] if f.page==session.old.board.INTRO else ['play']) and f.page in (session.old.board.INTRO,session.old.board.RULES)
            rights.add(110)
        else:
            b=g['board'];active=session.old.board.read_board(e._raw,e._match_game.attempts)
            assert f.page==session.old.board.PLAY and b['attempts']==active.attempts==v[326]
            labels=[ids[active.card_ids[k]-1].lower() if active.card_ids[k] else 'card'+str(k) for k in active.selectable]
            assert g['options']==labels,(label,j,g['options'],labels)
            for pos,(name,up) in enumerate(case['layout']):
                if b['actual'][pos] is None:
                    assert b['visible'][pos]=='removed' and b['uuids'][pos] is None and pos not in active.selectable and pos!=active.first
                else:
                    assert [b['actual'][pos],b['upgrades'][pos]]==[name,up] and b['uuids'][pos]==source_ids[pos]
                    assert b['visible'][pos]==(name if pos==active.first else 'back')
            rights.update(active.bindings())
        assert set(source.legal(f))==rights and f.policy_mask==f.supported_actions and not f.action_gaps and not edition.checks.audit_frame(f)
        if j and rows[j-1].get('label','').startswith(('try','drop')):
            prior=rows[j-1]
            assert (g['board'],g['options'],g['deck'],g['hp'],g['relics'])==(prior['board'],prior['options'],prior['deck'],prior['hp'],prior['relics'])
        cmd=g.get('cmd')
        if cmd is None:continue
        if j in errors:
            assert 'cannot be used' in errors[j] and 70+int(cmd.split()[-1]) not in rights
            actions.append(dict(cmd=cmd,rejected=errors[j]))
            continue
        action=(105 if cmd.startswith('potion discard') else 110)+int(cmd.split()[-1])
        task=g['label']
        if task.startswith('tile'):assert active.bindings()[action]==81+int(task[4:])
        prior=f;f=source.step(s,f,action)
        assert not edition.checks.audit_transition(prior,action,f)
        actions.append(dict(cmd=cmd,public=action,physical=int(task[4:]) if task.startswith('tile') else None))
    chosen=[int(x[4:]) for x in r['inputs'] if x.startswith('tile')]
    won=case['layout'][chosen[0]] if case['layout'][chosen[0]]==case['layout'][chosen[1]] else None
    base_deck=rows[0]['deck'];end=rows[-1]['deck'];new=end[len(base_deck):]
    assert base_deck==end[:len(base_deck)] and [x[:2] for x in new]==([won] if won else [])
    if new:assert new[0][2] not in set(source_ids)|{x[2] for x in base_deck}
    return dict(index=i,label=label,frames=len(rows),clicked=chosen,won=won,menu_end=rows[-1]['options'],source=source.campaign.sha(path),actions=actions)

def run():
    result=[check(i,label) for i,plans in original.PLANS.items() for label in plans]
    report=dict(signature=edition.interface_signature().state_sha256,frame_count=sum(z['frames'] for z in result),source=RETAIL,branches=result)
    source.campaign.write(source.HERE/'COMPARISON.json',report)
    print(report['frame_count'],flush=True)
if __name__=='__main__':run()
