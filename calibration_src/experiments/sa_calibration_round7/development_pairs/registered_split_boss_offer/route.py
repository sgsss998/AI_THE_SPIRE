"""Follow original inputs after the repaired choice until the next independently owned combat boundary."""
from . import source,edition,session
from ...ordinary_pairs.horn import cards
from ..registered_setup_optional.paired import retail_cost

def snapshot(e,f,g):
    names=e._source._backend.CARD_IDS;v=f.state.vector;w=g['combat_state'];expected=w['player'];hand=cards(e)[0]
    game=[(r['id'],r['upgrades'],r['cost']) for r in w['hand']]
    actual=[(names[r[0]-1],r[2],retail_cost(r,names)) for r in hand]
    return dict(resources=(v[0],v[1],v[2],v[3],v[900],v[901])==(g['current_hp'],g['max_hp'],g['gold'],g['floor'],expected['block'],expected['energy']),hand=actual==game)
def run():
    doc,rows=source.read();e,s,f=source.replay(edition,260);events=[];stop=None
    for z in rows[260:]:
        g=z['before']['raw']['game_state'];actors=g['combat_state']['monsters']
        if len(actors)>5:
            stop=dict(index=z['index'],reason='Seven original monster positions are covered by the separate roster comparison');break
        try:fields=snapshot(e,f,g)
        except ValueError as exc:
            stop=dict(index=z['index'],reason=str(exc));break
        a=z['aid']
        if not all(fields.values()) or f.action_gaps or a>=len(f.supported_actions) or not f.supported_actions[a]:
            stop=dict(index=z['index'],action=a,fields=fields,gaps=f.action_gaps,model_controls=source.legal(f));break
        before=f;f=source.step(s,f,a);assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(before,a,f)
        events.append(dict(index=z['index'],command=z['command'],action=a,captured=z['before']['raw_hash'],matched=fields))
    assert len(events)>=2 and events[0]['index']==261
    source.files.write(source.HERE/'ROUTE_18.json',dict(signature=edition.interface_signature().state_sha256,previous=source.files.sha(source.PREVIOUS),
                      original=doc['journal_sha256'],confirmed_original_inputs_through=events[-1]['index'],checks=events,stop=stop))
    print(events[-1],stop,flush=True)
if __name__=='__main__':run()
