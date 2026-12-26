            g=q['game_state'];b=plan['branch'];page=g['screen_type'];ss=g['screen_state']
            if g['floor']!=12 or (g['current_hp'],g['max_hp'],g['gold'])!=(36,76,76):continue
            belt=[(p['id'],p['can_use'],p['can_discard']) for p in g['potions']]
            ids=tuple(p[0] for p in belt);held=('FairyPotion','EntropicBrew')
            if len(rows)==0:
                if signature(q)!=signature(history[-1]['after']['raw']):continue
                cmd=plan['command']
            elif len(rows)==1 and b!='leave':
                if b=='first' and ids!=('Potion Slot','EntropicBrew'):continue
                if b=='second' and ids!=('FairyPotion','Potion Slot'):continue
                if b=='brew' and (ids[0]!='FairyPotion' or ids[1] in ('EntropicBrew','Potion Slot')):continue
                cmd='choose 0'
            else:
                if page!='MAP' or ids!=tuple(p[0] for p in rows[-1]['belt']):continue
                cmd=None
            if cmd and (page!='EVENT' or ss.get('event_id')!='Golden Wing' or g.get('choice_list')!=['leave']):continue
            rows.append(dict(screen=page,options=ss.get('options',[]),choices=g.get('choice_list'),belt=belt,commands=q['available_commands'],
                             hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],deck=faces(g['deck']),
                             relics=[(r['id'],r['counter']) for r in g['relics']],map_node=ss.get('current_node'),cmd=cmd))
            if cmd is None:return save('settled')
            print(cmd,flush=True);deadline=time.monotonic()+90
