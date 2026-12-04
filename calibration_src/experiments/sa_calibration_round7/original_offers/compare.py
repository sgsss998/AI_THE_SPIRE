"""Decode the original combat card-picker and compare its physical card and potion objects."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round3.fresh import replay as view
from ..seven_runner import native_retail as prior,geometry
from ..native_evidence import compare as audit
from ..shop_range.audit import POT
from . import paired

def binding(row,frame,engine,captures):
    snap=row['before']
    game=snap['raw']['game_state']
    menu=game['screen_state']
    if game['screen_type']!='CARD_REWARD' or not game.get('combat_state') or frame.state.vector[6:8]!=(9,1):
        return None
    actual=captures.get((snap['session'],snap['sequence']))
    if not actual:return None
    original=actual['independent_legal_actions']
    if (not original['boundary']['admissible'] or original['boundary']['room_phase']!='COMBAT'
            or original['boundary']['screen']!='CARD_REWARD' or original['status']!='complete' or original['unknown_domains']):
        return None
    raw=engine._source._current
    if (raw is None or raw is not engine._raw or raw.engine_steps!=frame.engine_steps
            or raw.choice_metadata['selection']['task_name']!='DISCOVERY' or raw.choice_metadata['packet_sha256']!=raw.packet_sha256
            or menu.get('bowl_available') or menu.get('skip_available') not in (True,False)):
        return None
    options=raw.choice_metadata['choices']
    native_cards=menu['cards']
    has_skip=menu['skip_available']
    if len(native_cards)!=3 or len(options)!=3+int(has_skip):return None
    ids={}
    legal=original['semantic_actions']
    for i,(card,choice) in enumerate(zip(native_cards,options[:3],strict=True)):
        row_at=322+6*i;data=frame.state.vector[row_at:row_at+6]
        src=choice['source_ref'];identity=choice['card_identity']
        commands=[x for x in legal if x['type']=='choose' and x.get('choice_index')==i]
        if (len(commands)!=1 or (commands[0]['object_uuid'],commands[0]['object_id'])!=(card['uuid'],card['id'])
                or not data[5] or data[0]!=1 or choice['kind_name']!='CARD' or choice['slot']!=i
                or identity['observation_id']!=data[1] or identity['native_id']!=card['id'] or data[2]!=card['upgrades']
                or src['container']!='displayed_card_offers' or src['public_slot']!=i or src['base_offset']!=row_at
                or not any((b.policy_id,b.simulator_id,b.choice_row,b.operation)==(110+i,81+i,i,'select_offered_card') for b in raw.bindings)
                or not engine._source._env.is_valid(81+i)):
            return None
        ids[110+i]=dict(original_card=card['id'],original_uuid=card['uuid'],original_position=i)
    if has_skip:
        if not any(x['type']=='skip' for x in legal) or not any((b.policy_id,b.simulator_id,b.operation)==(177,84,'skip_offers') for b in raw.bindings):
            return None
        ids[177]=dict(original_skip=True)
    elif any(x['type']=='skip' for x in legal) or raw.backend_mask[84]:return None
    for control in legal:
        if control['type'] in ('choose','skip'):continue
        kind=control['type'];slot=control.get('potion_index')
        if kind not in ('potion_use','potion_discard') or type(slot) is not int or not 0<=slot<frame.state.vector[16]:return None
        p=game['potions'][slot];pid=control['object_id']
        model=POT.get(int(frame.state.vector[17+slot]))
        if p['id']!=pid or not model or view.norm(model)!=view.norm(p['name']):return None
        if kind=='potion_use' and (control.get('target_slot') is not None or p['requires_target'] or not p['can_use']):return None
        aid=(70 if kind=='potion_use' else 105)+slot
        if aid in ids:return None
        ids[aid]=dict(original_potion=pid,slot=slot,operation=kind)
    return ids,[view.card(c) for c in native_cards]

def original_action(row,frame,engine):
    bound=binding(row,frame,engine,view.NATIVE)
    if bound and row['aid'] in bound[0]:return row['aid'],bound[0][row['aid']]
    return prior.original_action(row,frame,engine)

def inspect(frame,engine,row):
    if not binding(row,frame,engine,view.NATIVE):return prior.inspect(frame,engine,row)
    return bind(prior.previous.inspect,original_action=original_action)(frame,engine,row)

def make_comparator(sig):
    previous=prior.make_comparator(sig)
    def compare(engine,frame,snap):
        diff=previous(engine,frame,snap)
        proof=binding(dict(before=snap),frame,engine,view.NATIVE)
        if proof:
            faces=proof[1]
            if diff.get('offered_cards')==dict(model=None,original=faces):del diff['offered_cards']
            if diff.get('page')==dict(model=9,original=10):del diff['page']
        return diff
    return compare

def raw(folder,edition,dev=False):
    sig=import_module(edition).interface_signature()
    methods=SimpleNamespace(make_comparator=make_comparator,original_action=original_action,inspect=inspect,
        coordinates=prior.coordinates,actual_seven=prior.actual_seven,decoded=prior.decoded,wall=prior.wall)
    with geometry.using(sig):return paired.run(folder,edition,dev,methods)
adjudicate=bind(audit.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
run=bind(audit.run,adjudicate=adjudicate)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('edition');p.add_argument('destination',type=Path)
    a=p.parse_args();run(a.folder,a.edition,a.destination)
