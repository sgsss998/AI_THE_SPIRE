            g=q['game_state'];page,choice,hp,held,cmd=plan['steps'][len(stages)]
            options=g.get('choice_list',[])
            if g['screen_type']!=page or options!=[choice] or g['current_hp']!=hp:continue
            belt=[[x['id'],x['can_use'],x['can_discard']] for x in g['potions']]
            if (belt[0][0]=='LiquidMemories')!=held:continue
            stages.append(dict(screen=page,choice=choice,hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
                               floor=g['floor'],wheel=(root/'wheel').read_text().split(',')[:4] if (root/'wheel').is_file() else None,belt=belt,commands=q['available_commands'],cmd=cmd,
                               deck=faces(g['deck']),relics=[[r['id'],r['counter']] for r in g['relics']]))
            if cmd is None:return save('settled')
            print(cmd,flush=True);deadline=time.monotonic()+50
