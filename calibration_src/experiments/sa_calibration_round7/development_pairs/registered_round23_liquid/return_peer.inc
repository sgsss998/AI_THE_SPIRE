            if before is None:
                if signature(q)!=signature(history[-1]['after']['raw']):continue
                game=q['game_state'];menu=game['screen_state'].get('cards',[])
                pile=game['combat_state']['discard_pile']
                if game['screen_type']!='GRID' or not 0<=card<len(menu) or [z['uuid'] for z in menu]!=[z['uuid'] for z in pile]:
                    return save('different_discard_grid',q)
                before=q;print('choose '+str(card),flush=True);deadline=time.monotonic()+45;continue
            game=q['game_state'];battle=game.get('combat_state',{})
            if game['screen_type']!='NONE' or not battle:continue
            wanted=before['game_state']['screen_state']['cards'][card]
            old_hand=before['game_state']['combat_state']['hand']
            if len(battle['hand'])!=len(old_hand)+1:continue
            if battle['hand'][-1]['uuid']!=wanted['uuid']:return save('wrong_card_returned',q)
            return save('settled',q)
