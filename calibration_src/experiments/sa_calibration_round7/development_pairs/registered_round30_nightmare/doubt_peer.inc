            if before is None:
                if signature(q)!=signature(history[-1]['after']['raw']):continue
                before=q;last=None;(root/'armed').touch();continue
            game=q['game_state'];combat=game.get('combat_state') or {}
            if not last:
                if not (root/'updates').is_file() or game['current_hp']!=4+plan['delta']:continue
                last='end';print('end',flush=True);continue
            if game['screen_type']=='GAME_OVER' or (plan['delta'] and combat.get('turn')==6 and 'end' in q['available_commands']):
                return save('settled',q)
