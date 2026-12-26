"""Bind original discard grid gestures to the physical discard pile of the public simulator."""
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...liquid_memories.single import session as liquid
from ..registered_random12_boundaries import compare as older
from ..registered_rewards_and_guardian import originals
from ..registered_book_and_event_transforms import edition

HERE=Path(__file__).resolve().parent


def menu(row,f,e):
    if f.page!=liquid.PAGE or f.done or f.action_gaps or f.supported_actions!=f.policy_mask:
        return
    g=row['before']['raw']['game_state'];ui=g['screen_state'];b=g.get('combat_state') or {}
    if g['screen_type']!='GRID' or not b or ui.get('num_cards')!=1 or any(ui.get(k) for k in
          ('selected_cards','for_transform','confirm_up','any_number','for_upgrade','for_purge')):
        return
    if ('choose' not in row['before']['raw']['available_commands'] or
        any(p['id']!='Potion Slot' for p in g['potions'])):
        return
    raw=e._raw
    if raw is not e._source._current or f.engine_steps!=raw.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']:
        return
    source=raw.choice_metadata['selection'];options=raw.choice_metadata['choices']
    if source['task_name']!='LIQUID_MEMORIES_POTION' or source['pick_count']!=1 or not source['combat_select_active']:
        return
    cards=ui['cards'];discard=b['discard_pile'];hand,storage=liquid.objects(e._source._env)
    n=len(storage)
    if not 2<=n<=60 or not n==len(cards)==len(discard)==len(options):
        return
    actual=lambda c:(c['id'],c['upgrades'])
    face=lambda c:(e._source._backend.CARD_IDS[int(c[0])-1],int(c[2]))
    if [face(x) for x in hand]!=list(map(actual,b['hand'])):
        return
    uuids=[x['uuid'] for x in discard]
    if len(set(uuids))!=n or {x['uuid'] for x in cards}!=set(uuids) or len({o[1] for o in hand+storage})!=len(hand)+n:
        return
    native_faces=[actual(x) for x in discard];model_faces=[face(x) for x in storage]
    # The game and simulator may enumerate opposite ends of a pile. Accept only a unique physical order.
    orders=[seq for seq in (list(range(n)),list(reversed(range(n)))) if [model_faces[j] for j in seq]==native_faces]
    if len(orders)!=1:
        return
    if [i for i,x in enumerate(f.supported_actions) if x]!=list(range(110,110+n)) or row['legal']!=list(range(110,110+n)):
        return
    result={}
    for j,card in enumerate(cards):
        place=uuids.index(card['uuid']);i=orders[0][place];o=options[i];k=322+6*i
        if (actual(card)!=native_faces[place] or not o['legal'] or not o['described'] or o['sim_action']!=81+i
            or o['card_identity']['native_id']!=card['id'] or o['card_identity']['observation_id']!=storage[i][0]
            or o['source_ref']['container']!='bc.cards.discardPile' or o['source_ref']['public_slot']!=i
            or f.state.vector[k:k+6]!=(1,storage[i][0],storage[i][2],0,0,1) or not e._source._env.is_valid(81+i)):
            return
        result[110+j]=(110+i,dict(original_uuid=card['uuid'],original_discard=place,model_object=storage[i][1],
                                  model_discard=i,card=actual(card),source='Liquid Memories discard pile'))
    return result


def controls(prev):
    def forward(r,f,e):
        table=menu(r,f,e)
        if table and r['aid'] in table and r['command']=='choose '+str(r['aid']-110):
            return table[r['aid']]
        return prev.original_action(r,f,e)
    def reverse(a,r,f,e):
        table=menu(r,f,e)
        if table:
            for k,(command,_) in table.items():
                if a==command:return 'choose '+str(k-110)
        return prev.model_to_original(a,r,f,e)
    def inspect(f,e,r):
        out=prev.inspect(f,e,r);table=menu(r,f,e)
        if not table:return out
        mapped={a for a,d in table.values()}
        return dict(out,unbound=[x for x in out['unbound'] if not(x.get('retail_action') in table and
                    x.get('evidence',{}).get('reason')=='different page')],
                    unmatched_model_actions=[x for x in out['unmatched_model_actions'] if x not in mapped],
                    liquid_physical_bindings={k:d for k,(a,d) in table.items()})
    def comparator(sig):
        standard=prev.make_comparator(sig)
        def compare_page(e,f,snap):
            out=standard(e,f,snap)
            if f.page!=liquid.PAGE or out.get('page')!={'model':9,'original':4}:
                return out
            game=snap['raw']['game_state']
            cards=game['screen_state'].get('cards',[])
            if not menu(dict(before=snap,legal=list(range(110,110+len(cards)))),f,e):
                return out
            # Both pages expose the same physical single choice. Retain every other field difference.
            return {k:v for k,v in out.items() if k!='page'}
        return compare_page
    return SimpleNamespace(**dict(vars(prev),original_action=forward,model_to_original=reverse,inspect=inspect,make_comparator=comparator))


def suite(ed,folder,extra_controls=()):
    def compose(previous):
        active=controls(previous.methods)
        for wrap in extra_controls:
            active=wrap(active)
        return older.compose(SimpleNamespace(**dict(vars(previous),methods=active)))
    prior=SimpleNamespace(**dict(vars(originals.previous),compose=compose))
    return bind(originals.suite,previous=prior)(ed,folder)

if __name__=='__main__':
    suite(edition,HERE).run(23)
