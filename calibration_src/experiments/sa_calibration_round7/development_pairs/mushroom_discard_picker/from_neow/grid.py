"""Bind the actual six-slot Liquid Memories grid by UUID order, including identically named cards."""
from ..session import memory

def original_action(row,frame,engine,prior):
    g=row['before']['raw']['game_state']
    if frame.page!=memory.PAGE or g['screen_type']!='GRID':return prior(row,frame,engine)
    raw,hand,pile=engine._single_memory
    cmd=row['command'].split();ui=g['screen_state'];cards=ui['cards'];discard=g['combat_state']['discard_pile']
    if (len(cmd)!=2 or cmd[0]!='choose' or row['aid']!=110+int(cmd[1]) or row['aid'] not in row['legal']
            or ui.get('num_cards')!=1 or ui.get('any_number') or ui.get('confirm_up') or len(cards)!=len(pile)
            or [c['uuid'] for c in cards]!=[c['uuid'] for c in discard] or len({c['uuid'] for c in cards})!=len(cards)
            or raw is not engine._raw or (hand,pile)!=memory.objects(engine._source._env)):
        raise ValueError('Liquid Memories lacks the same physical grid')
    names=engine._source._backend.CARD_IDS
    if [(c['id'],c['upgrades'],c['cost']) for c in cards]!=[(names[z[0]-1],z[2],z[4]) for z in pile]:
        raise ValueError('Original and simulation disagree on the physical discard order')
    ix=int(cmd[1]);a=110+ix
    if not 0<=ix<len(pile) or not frame.supported_actions[a]:raise ValueError('No such physical discard card')
    return a,dict(original_uuid=cards[ix]['uuid'],simulated_occurrence=pile[ix][1],slot=ix)
