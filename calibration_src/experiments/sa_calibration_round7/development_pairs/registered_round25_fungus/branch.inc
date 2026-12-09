            if not states:
                if signature(q)!=signature(prefix[-1]['after']['raw']):continue
                if not (root/'armed').exists():
                    (root/'armed').write_bytes(b'1')
                    continue
                if not frames():continue
                record('before',q,'play 2 '+('1' if mode=='other' else '0'))
                deadline=time.monotonic()+90
                continue
            if screen!='NONE' or not b:continue
            if len(states)==1:
                if len(b['hand'])!=4:continue
                record('after_strike',q,None if mode=='wait' else 'play 3')
                continue
            if states[-1]['label']=='after_strike' and mode=='wait':
                if len(frames())<states[-1]['frame']+120 or b['monsters'][0]['powers']:continue
                record('after_wait',q,'play 3')
                continue
            if states[-1]['command']=='play 3' and len(b['hand'])==3:
                record('after_defend',q,'play 3 1')
                continue
            if states[-1]['command']=='play 3 1' and len(b['hand'])==2:
                record('after_second_strike',q)
                return save('settled')
