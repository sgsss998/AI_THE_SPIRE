                if states[-1]['label'] in ('hold_hand','hold_selected'):
                    if len(frames())<states[-1]['frame']+120 or actors[0]['powers']:continue
                    record('elapsed_in_hand',q,'key CARD_2' if states[-1]['label']=='hold_hand' else 'key CONFIRM')
                    continue
                if screen=='HAND_SELECT' and not sel and states[-1].get('command')=='play 3':
                    if mode=='fungus_hand_wait':record('hold_hand',q)
                    else:record('hand',q,'key CARD_2')
                elif screen=='HAND_SELECT' and sel and states[-1].get('command')=='key CARD_2':
                    if mode=='fungus_selected_wait':record('hold_selected',q)
                    else:record('selected',q,'key CONFIRM')
                elif screen=='NONE' and states[-1].get('command')=='key CONFIRM':
