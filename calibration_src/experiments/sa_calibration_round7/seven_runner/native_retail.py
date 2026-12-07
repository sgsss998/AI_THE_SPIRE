"""Bind original commands and all seven original monster objects independently of the public model mask."""
from dataclasses import replace
from functools import lru_cache
from importlib import import_module
import sys
from experiments.sa_calibration_round3.fresh import replay as view
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from verify.lightspeed_adapter import monster_id
from .. import retail as previous,boss_receipts
from ..background_native import after_boss,shop_evidence
from ..background_native.original_visible_menu import REST_OPTIONS
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..background_native import verify_fresh_offline as original
from ..double_split import coordinates,session
from . import geometry
from . import native_replay as wall
def old_coordinates(frame):
    return replace(frame,action_version=geometry.POLICY_VERSION,supported_actions=frame.supported_actions[:193],
                   policy_mask=None if frame.policy_mask is None else frame.policy_mask[:193])


@lru_cache(maxsize=1)
def tools():
    sys.path.insert(0,str(original.HERE))
    try:peer=import_module('fresh_peer')
    finally:sys.path.pop(0)
    return peer.native_tools(original.config())

def actual_seven(game):
    actors=(game.get('combat_state') or {}).get('monsters',[])
    return len(actors)==7
def native_frame(f):
    shape=geometry.current()
    if not shape.seven:return f
    end=shape.extra_at+106
    return replace(f,state=replace(f.state,vector=f.state.vector[:end]),supported_actions=f.supported_actions[:223],
                   policy_mask=None if f.policy_mask is None else f.policy_mask[:223])
def inventory(raw,legacy_rules=None,old_action=None):
    """Use the original readiness controls with the four physical children and put targets back at original positions."""
    from . import native_menu
    if old_action is None or legacy_rules is None:old_action,legacy_rules,*_=tools()
    return native_menu.inventory(raw,legacy_rules,old_action)

def combat_offers(snap,frame,engine):
    game=snap['raw']['game_state']
    if game['screen_type']!='CARD_REWARD' or game.get('room_phase')!='COMBAT':
        return None
    from ..original_offers.compare import binding
    return binding({'before':snap},frame,engine,view.NATIVE)

def original_action(row,frame,engine):
    snap=row['before']
    native=snap['raw']['game_state'];cmd=row['command']
    if native['screen_type']=='SHOP_SCREEN' and frame.page=='SHOP_SCREEN' and 110<=row['aid']<170:
        capture=view.NATIVE.get((snap['session'],snap['sequence']))
        if capture:
            try:
                menu=shop_evidence.original_shop_evidence(snap['raw'],capture)
                choices=[a for a in menu['actions'] if a['type']=='choose'] if menu else []
                slot=row['aid']-110
                if slot<len(choices):
                    item=choices[slot]['merchandise']
                    model=shop_evidence.model_shelf(frame,engine)
                    aid=shop_evidence.bind_merchandise(item,engine,model)
                    if aid is not None:
                        return aid,dict(binding='Original physical merchant slot and price',merchandise=item)
            except (KeyError,TypeError,ValueError):
                pass
    if native['screen_type']=='REST' and native['screen_state']['has_rested'] is False and 110<=row['aid']<170:
        options=native['screen_state']['rest_options']
        slot=row['aid']-110
        if not 0<=slot<len(options) or options[slot] not in REST_OPTIONS or frame.state.vector[6]!=7:
            return None,dict(reason='Original campfire option or candidate page is absent')
        wanted=REST_OPTIONS.index(options[slot])
        candidates=[]
        for i in range(60):
            begin=322+6*i
            choice=frame.state.vector[begin:begin+6]
            if choice[:2]==(10,wanted) and choice[5] and frame.supported_actions[110+i]:
                candidates.append(110+i)
        evidence=dict(rest_option=options[slot],native_slot=slot,candidate_choices=candidates)
        return (candidates[0] if len(candidates)==1 else None),evidence
    offer=combat_offers(row['before'],frame,engine)
    if offer and row['aid'] in offer[0]:
        return row['aid'],offer[0][row['aid']]
    if not actual_seven(native):return after_boss.action(row,old_coordinates(frame),engine)
    addr=coordinates.parse_command(cmd)
    if addr is not None:
        if not geometry.current().seven:return None,dict(reason="No seven-position contract")
        aid=coordinates.retail_action(cmd,native,native_frame(frame),engine,require_enabled=False)
        return aid,dict(native_command=cmd,physical_item=addr.item,physical_monster=addr.target,object_id=native['combat_state']['monsters'][addr.target]['id'])
    if row['aid']>=193:return None,dict(reason='An extended action requires an actual native command with its own semantics',command=cmd)
    return previous.original_action(row,old_coordinates(frame),engine)

def inspect(frame,engine,row):
    raw=row['before']['raw'];game=raw['game_state']
    if not actual_seven(game):return bind(previous.inspect,original_action=original_action,
            bind_hand=lambda r,f,e:previous.bind_hand(r,old_coordinates(f),e))(frame,engine,row)
    menu=inventory(raw);mapped=set();missing=[];unbound=[]
    for number,command in menu.items():
        aid,detail=original_action(dict(row,command=command,aid=number),frame,engine)
        if aid is None:unbound.append(dict(retail_action=number,command=command,evidence=detail))
        elif not frame.supported_actions[aid]:missing.append(dict(retail_action=number,command=command,model_action=aid))
        else:mapped.add(aid)
    return dict(missing=missing,unbound=unbound,unmatched_model_actions=sorted(set(previous.wall.legal(frame))-mapped),
                map_return_only_control=False,declared_complete=frame.policy_mask is not None,selected_card_native_clicks=[])

def decoded(game,frame,engine):
    native,model=boss_receipts.decoded(game,frame,engine)
    if not actual_seven(game) or not geometry.current().seven or frame.state.vector[1770]!=7:return native,model
    z=coordinates.rows(native_frame(frame));orig=game['combat_state']['monsters']
    model['incoming']=[[int(x[8]),int(x[9])] for x in z]
    for label,live in (('all_living_monster_powers',True),('corpse_powers',False)):
        native[label]=[];model[label]=[]
        for m,q in zip(orig,z,strict=True):
            if (m['current_hp']>0 and not m.get('is_gone'))!=live:continue
            p=powers(m['powers'],q,0,'monsters')
            native[label].append(p['original']);model[label].append(p['model'])
    return native,model

def make_comparator(sig):
    check=previous.make_comparator(sig)
    def examine(engine,frame,snap):
        d=check(engine,old_coordinates(frame),snap);g=snap['raw']['game_state']
        offer=combat_offers(snap,frame,engine)
        if offer:
            if d.get('offered_cards')=={'model':None,'original':offer[1]}:
                del d['offered_cards']
            if d.get('page')=={'model':9,'original':10}:
                del d['page']
        if not actual_seven(g):return d
        if not geometry.current().seven or frame.state.vector[1770]!=7:
            d['seven_monster_count']=dict(original=7,model=frame.state.vector[1770]);return d
        z=coordinates.rows(native_frame(frame));orig=view.original(snap);mnames=engine._source._backend.MONSTER_NAMES
        physical=[[view.norm(monster_id(mnames[int(q[0])-1])),*map(int,q[1:4])] for q in z]
        intents=[[row[0],int(q[7])] for row,q in zip(physical,z) if q[1]>0 and not q[4]]
        for key,actual in (('enemies',physical),('enemy_intents',intents)):
            if key not in orig:continue
            if orig[key]!=actual:d[key]=dict(original=orig[key],model=actual)
            else:d.pop(key,None)
        return d
    return examine
