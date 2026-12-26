"""The two recorded two-enemy first-decisions with a second exact capture before the first play."""
from copy import deepcopy
from .replay import INTENT,MONSTER,ROW_ENCOUNTERS


class MultiEntry:
    def __init__(self,linker):
        self.linker=linker

    def match(self,point,from_map,command,settled,next_command,frame):
        pairs={'0053':'0053_settled','0072':'0072_settled'}
        if (pairs.get(point.name)!=settled.name or from_map.game['screen_type']!='MAP' or
                not command.startswith('choose ') or not next_command.startswith('play ') or
                any(not p.payload['stable_combat'] or p.payload['turn']!=1 or p.game['screen_type']!='NONE'
                    or any(r['id']=='Runic Dome' for r in p.payload['relics']) for p in (point,settled))):
            return None
        old=point.payload;new=settled.payload
        intended=deepcopy(old)
        bridge=deepcopy(point.game)
        floor=point.game['floor']
        entry=ROW_ENCOUNTERS[floor]
        if not (entry[0]<=point.index<=entry[1] and old['room_class'].endswith('.MonsterRoom')
                and old['act']==1 and tuple(m['id'] for m in old['monsters'])==entry[2]
                and len(old['monsters'])==len(new['monsters'])==2):return None
        observed=[]
        for i,(a,b) in enumerate(zip(old['monsters'],new['monsters'])):
            if (a['id']!=b['id'] or a['id']!=MONSTER.get(int(frame.state.vector[993+i*52])) or
                    a.get('intent_visible') is not True or b.get('intent_visible') is not True or
                    a.get('intent')!='DEBUG' or b.get('intent') in (None,'NONE','DEBUG','UNKNOWN') or
                    any(m.get(k) is not False for m in (a,b) for k in
                        ('escaped','half_dead','is_dead','is_dying','is_escaping')) or a['hp']<=0 or b['hp']<=0):
                return None
            fields=['intent']
            attack=b['intent'].startswith('ATTACK')
            if attack:
                if (type(b.get('intent_display_damage')) is not int or b['intent_display_damage']<0 or
                        type(b.get('intent_is_multi')) is not bool or (b['intent_is_multi'] and
                        (type(b.get('intent_display_hits')) is not int or b['intent_display_hits']<=0))):return None
                fields+=['intent_display_damage','intent_display_hits']
            for key in fields:intended['monsters'][i][key]=b[key]
            bridge_monster=bridge['combat_state']['monsters'][i]
            after_bridge=settled.game['combat_state']['monsters'][i]
            if (bridge_monster['id']!=a['id'] or bridge_monster['intent']!=a['intent'] or
                    after_bridge['intent']!=b['intent']):return None
            bridge_monster['intent']=b['intent']
            display=[b['intent'],b['intent_display_damage'] if attack else 0,
                     (b['intent_display_hits'] if b['intent_is_multi'] else 1) if attack else 0]
            block=993+52*i
            model=[INTENT.get(int(frame.state.vector[block+7])),*map(int,frame.state.vector[block+8:block+10])]
            if display!=model:return None
            observed.append(dict(slot=i,native_id=a['id'],old=a['intent'],settled_display=display,model_display=model))
        if intended!=new or bridge!=settled.game:return None
        extra=lambda point:{k:v for k,v in point.snapshot['raw'].items() if k not in ('game_state','capture_alignment')}
        if extra(point)!=extra(settled):return None
        proof=self.linker.link(point,from_map,command,settled,next_command)
        if proof is not None:proof['enemies']=observed
        return proof
