import gzip,json
from hashlib import sha256
from dataclasses import asdict
from . import compare, controls, source
from ...event_results.session import deck
from ...wall.verify import legal
from ..following_combat.capture import step
from ..combined_combat import native_compare as combined,edition as combined_edition
from ..card_instances_fresh.prefix import journal,consistent


def compare_game(engine, frame, snapshot):
    raw=snapshot['raw']['game_state'];v=frame.state.vector
    assert frame.page==raw['screen_type']
    assert (v[0],v[1],v[2],v[3])==(raw['current_hp'],raw['max_hp'],raw['gold'],raw['floor'])
    names=engine._source._backend.CARD_IDS
    assert [[names[k-1],up] for k,up in deck(v)]==[[c['id'],c['upgrades']] for c in raw['deck']]
    return dict(screen=frame.page,hp=v[0],max_hp=v[1],gold=v[2],deck_len=len(raw['deck']),floor=v[3])


def branch(row, module, methods):
    e,s,f,registered=source.reached(module)
    choices=controls.menu(row,f,e);opening=compare_game(e,f,row['before'])
    for c in choices:
        copy=dict(row,aid=c.native,command=c.command)
        action,evidence=methods.original_action(copy,f,e)
        assert action==c.model and methods.model_to_original(action,copy,f,e)==c.command
        assert evidence['physical_row']==c.physical and evidence['native_uuid']==c.uuid
    ids=legal(f);review=methods.inspect(f,e,row)
    assert all(not review[k] for k in ('missing','unbound','unmatched_model_actions')) and review['declared_complete']
    selected,proof=methods.original_action(row,f,e);assert selected==row['aid']
    new=step(s,f,selected);after=compare_game(e,new,row['after'])
    g=row['before']['raw']['game_state'];w=row['after']['raw']['game_state']
    assert all(g[k]==w[k] for k in ('gold','relics','potions')) and w['screen_state']['rewards']==[]
    if proof['kind']=='bowl':
        assert w['deck']==g['deck'] and after['hp']==opening['hp']+2 and after['max_hp']==opening['max_hp']+2
    elif proof['kind']=='card':
        card=g['screen_state']['cards'][selected-110];assert card['uuid']==proof['native_uuid']
        assert [(x['id'],x['upgrades'],x['uuid']) for x in w['deck']]==[(x['id'],x['upgrades'],x['uuid']) for x in [*g['deck'],card]]
        assert opening['hp']==after['hp'] and opening['max_hp']==after['max_hp']
    else:raise AssertionError(proof)
    return dict(choices=[asdict(c) for c in choices],model_actions=ids,chosen=proof,before=opening,after=after)


def run():
    original=journal(source.ORIGINAL/'ACTIONS.jsonl')
    live=source.campaign.read(source.HERE/'LIVE_BRANCH.json')
    archive=source.HERE/live['archive']
    assert source.campaign.sha(archive)==live['archive_sha256']
    data=gzip.decompress(archive.read_bytes());assert sha256(data).hexdigest()==live['journal']
    fork=[json.loads(l) for l in data.splitlines()]
    assert fork[-1]==live['branch'] and len(fork)==live['prefix']+1
    forward={};reverse={}
    for i,(x,y) in enumerate(zip(original,fork)):
        assert x['index']==y['index']
        if i<live['prefix']:assert (x['aid'],x['command'])==(y['aid'],y['command'])
        for phase in ('before','after') if i<live['prefix'] else ('before',):
            first,second=x[phase]['raw'],y[phase]['raw']
            assert set(first['available_commands'])==set(second['available_commands'])
            assert consistent(first['game_state'],second['game_state'],forward,reverse) is None
    assert len(forward)==live['matched_card_uuids']
    chosen=original[live['prefix']]
    out={}
    for name,module,adapter in [('registered',source.full,compare.registered),('combined',combined_edition,compare.compose(combined))]:
        d=adapter.adjudicate(source.ORIGINAL,module.__name__,True)
        current=d['rows'][chosen['index']-1];assert d['checked_original_inputs']==d['original_inputs']==len(original) and d['naturally_replayed']
        assert current['status']=='executed' and current['public_action']==chosen['aid'] and not current['before'] and not current['after']
        w=current['action_review'];assert not any(w[k] for k in ('missing','unbound','unmatched_model_actions'))
        base=source.campaign.read(source.ORIGINAL/'COMPARISON.json')
        if name=='registered':
            source.campaign.write(source.HERE/'COMPARISON.json',d)
            assert base['unbound_or_different']!=d['unbound_or_different']
            assert all(r==p for r,p in zip(d['rows'],base['rows']) if r['index']!=chosen['index'])
        out[name]=dict(signature=module.interface_signature().state_sha256,checked=d['checked_original_inputs'],
                       floor=chosen['before']['raw']['game_state']['floor'],first_remaining=d['first_problem'],
                       original_card=branch(chosen,module,adapter.methods),live_bowl=branch(live['branch'],module,adapter.methods))
        print(name,d['checked_original_inputs'],d['first_problem'],flush=True)
    source.campaign.write(source.HERE/'RESULT.json',dict(index=chosen['index'],prior_original_inputs=live['prefix'],live_common_unique_cards=live['matched_card_uuids'],
                          editions=out,source=source.campaign.sha(source.ORIGINAL/'ACTIONS.jsonl'),current_binding=source.campaign.sha(source.HERE/'controls.py')))
if __name__=='__main__':run()
