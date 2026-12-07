"""Rebuild the narrow A193 game legality from an exactly paired CM/retail dialog observation."""
import re
from silent_env.action193 import ACTION_COUNT
from silent_env.native_compare import json_hash,capture_digest


def clean_text(value):
    return re.sub(r'#[rgbpyb]', '', value).strip()


def _mask(raw,native,*,require_standard_wallet=True):
    g=raw.get('game_state') or {}
    if (raw.get('in_game') is not True or raw.get('ready_for_command') is not True
            or raw.get('available_commands')!=['choose','key','click','wait','state']
            or (g.get('class'),g.get('ascension_level'),g.get('act'),g.get('floor'))!=('THE_SILENT',20,1,0)
            or g.get('is_screen_up') is not False or g.get('combat_state') is not None
            or g.get('room_type')!='NeowRoom' or g.get('room_phase')!='EVENT'
            or g.get('action_phase')!='WAITING_ON_USER' or g.get('screen_type')!='EVENT'):
        return None
    if (native.get('stable_decision') is not True or native.get('room_class')!='com.megacrit.cardcrawl.neow.NeowRoom'
            or native.get('room_phase')!='EVENT' or native.get('screen')!='NONE' or native.get('screen_up') is not False
            or native.get('act')!=1 or native.get('floor')!=0 or native.get('selection') is not None
            or native.get('stable_combat') or native.get('hand') or native.get('monsters')):
        return None
    diag=native.get('boundary_diagnostics') or {}
    if (diag.get('phase')!='WAITING_ON_USER' or diag.get('end_turn_queued') is not False
            or any(diag.get(x)!=0 for x in ('action_queue_size','monster_queue_size','card_queue_size'))):
        return None
    boundary=native.get('decision_boundary')
    if boundary is not None:
        if (boundary.get('kind')!='NONCOMBAT_WAIT' or boundary.get('admissible') is not True
                or boundary.get('screen_up') is not False or boundary.get('reasons')!=[]):
            return None
        diagnostics=boundary.get('diagnostics') or {}
        if any(diagnostics.get(x) is not False for x in
               ('popup_open','selection_ready','input_pending','peeking','auto_closing','screen_blocked')):
            return None
    for subject in (g,native):
        if [p.get('id') for p in subject.get('potions',[])]!=['Potion Slot']*2:
            return None
        if [(r.get('id'),r.get('counter')) for r in subject.get('relics',[])]!=[('Ring of the Snake',-1)]:
            return None
    if any(p.get('can_use') is not False or p.get('can_discard') is not False for p in g['potions']):
        return None
    if (g.get('gold')!=native.get('gold') or (require_standard_wallet and g.get('gold')!=99)
            or (g.get('current_hp'),g.get('max_hp'))!=(59,66)
            or (native['player']['hp'],native['player']['max_hp'])!=(59,66)):
        return None
    deck=lambda cards,key:[(c.get('id'),c.get('uuid'),c.get(key)) for c in cards]
    d=deck(g.get('deck',[]),'upgrades')
    if (d!=deck(native.get('master_deck',[]),'times_upgraded') or len(d)!=13 or len({row[1] for row in d})!=13
            or sorted(c for c,_,_ in d)!=sorted(['AscendersBane','Survivor','Neutralize']+['Strike_G','Defend_G']*5)
            or any(u!=0 or not uuid for _,uuid,u in d)):
        return None
    ui=native.get('public_ui') or {}
    fields=ui.get('fields') or {}
    if (ui.get('kind')!='EVENT' or ui.get('status')!='captured' or ui.get('decision_boundary') is not True
            or fields.get('event_class')!='com.megacrit.cardcrawl.neow.NeowEvent'
            or len(fields.get('dialogs') or [])!=1):
        return None
    dialog=fields['dialogs'][0]
    if dialog.get('type')!='room' or dialog.get('wait_for_input') is not True:
        return None
    screen=g['screen_state']
    options=screen.get('options') or []
    actual=dialog.get('options') or []
    words=g.get('choice_list') or []
    if screen.get('event_id')!='Neow Event' or len(options)!=len(actual) or len(options)!=len(words):
        return None
    if len(words)==1:
        if words[0].casefold() not in ('talk','对话'):
            return None
    elif len(words)!=4:
        return None
    for i,(button,entry,label) in enumerate(zip(actual,options,words)):
        if (button.get('slot')!=i or button.get('is_disabled') is not False or entry.get('choice_index')!=i
                or entry.get('disabled') is not False or clean_text(button['msg'])!=entry['text'].strip()
                or entry['label'].casefold()!=label.casefold()
                or not entry['text'].startswith('[') or not entry['text'].endswith(']')
                or entry['text'][1:-1].strip()!=entry['label']):
            return None
    return tuple(110<=i<110+len(words) for i in range(ACTION_COUNT))


def exact_mask(snapshot,capture,*,require_standard_wallet=True):
    raw=snapshot['raw']
    alignment=raw.get('capture_alignment') or {}
    proof=capture.evidence
    if (proof.get('exact_capture_binding') is not True or proof.get('bracket_verified') is not True
            or proof.get('pre_native_sha256')!=proof.get('post_native_sha256')
            or capture_digest(capture.payload)!=proof.get('post_native_sha256')
            or proof.get('bridge_sequence')!=snapshot['sequence'] or proof.get('bridge_session')!=snapshot['session']
            or proof.get('bridge_raw_sha256')!=snapshot['raw_hash'] or json_hash(raw)!=snapshot['raw_hash']
            or alignment.get('capture_id')!=proof.get('capture_id') or alignment.get('native_session')!=proof.get('native_session')):
        return None
    try:
        return _mask(raw,capture.payload,require_standard_wallet=require_standard_wallet)
    except (KeyError,TypeError,AttributeError,IndexError):
        return None
