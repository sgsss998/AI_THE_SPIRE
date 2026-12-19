"""Replay recorded public commands against an injectable model session. Stop at the first disagreement."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from experiments.policy_neow_opening.verify import expected
from silent_env.cost_semantics import native_to_backend_cost
from silent_env.native_compare import json_hash,load_native_capture,MONSTER_IDS
from silent_env.native_observation import ROW_ARCHIVE,ROW_ARCHIVE_SHA256,ROW_ENCOUNTERS,BLOCKS,POWER_MAP
from silent_env.observation import schema
from silent_env.policy_actions import POLICY_VERSION
from silent_env import action193

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PILOT=(ROOT/ROW_ARCHIVE).parent
ENUM=schema()['enums']
INTENT={i+1:k for k,i in ENUM['Intent'].items()}
MONSTER={ENUM['MonsterId'][k]+1:v for k,v in MONSTER_IDS.items()}
SYMBOLS={'M':'MONSTER','?':'EVENT','E':'ELITE','$':'SHOP','R':'REST','T':'TREASURE','B':'BOSS'}


def check(ok,why):
    if not ok:raise ValueError(why)


def read(p):
    return json.loads(p.read_bytes())


@dataclass
class Point:
    name: str
    index: int
    snapshot: dict
    payload: dict
    capture_id: str

    @property
    def game(self):
        return self.snapshot['raw']['game_state']


def load():
    path=PILOT/'commands.jsonl'
    check(sha256(path.read_bytes()).hexdigest()==ROW_ARCHIVE_SHA256,'Unreviewed command archive')
    commands=[json.loads(l) for l in path.open()]
    points={}
    primary=[]
    for directory in sorted((PILOT/'points').iterdir()):
        name=directory.name
        check(re.fullmatch(r'\d{4}(_settled)?',name),'Unknown boundary file')
        index=int(name[:4])
        snap=read(directory/'bridge_snapshot.json')
        proof=read(directory/'comparison.json')['exact_native_capture']
        cap=load_native_capture(directory/'native_prefix.jsonl',proof['capture_id'],
                                bridge_log=directory/'bridge_prefix.jsonl',scope=proof['source_scope'])
        check(proof['bracket_verified'] and proof['exact_capture_binding'] and
              snap['raw_hash']==cap.evidence['bridge_raw_sha256']==json_hash(snap['raw']) and
              snap['sequence']==cap.evidence['bridge_sequence'] and cap.payload==read(directory/'native_payload.json'),
              name+' evidence mismatch')
        obj=Point(name,index,snap,cap.payload,proof['capture_id'])
        points[snap['sequence']]=obj
        if len(name)==4:
            check(commands[index]['index']==index and commands[index]['snapshot']==snap,name+' post receipt mismatch')
            primary.append(obj)
    check(len(primary)==len(commands)==83 and len(points)==86,'Unexpected archive size')
    trace=[]
    for c in commands[1:]:
        i=c['index']
        receipt=read(PILOT/f'attempt_{i:04d}.json')
        check(receipt['request_id']==c['request_id'] and receipt['command']==c['command'] and
              receipt['status']=='observed_transition' and receipt['after']==primary[i].snapshot and
              receipt['causal_certainty']=='temporal_only' and receipt['protocol_ack'] is False,'Receipt mismatch')
        before=points[receipt['before']['sequence']]
        check(before.snapshot==receipt['before'] and before.index==i-1,'Incorrect input boundary')
        trace.append((before,c['command'],primary[i]))
    return primary,trace


def target(before,command):
    """Interpret the English CM command against its *input* frame, including hand occurrence and public enemy."""
    g=before.game
    n=before.payload
    words=command.split()
    verb=words[0]
    check(verb in before.snapshot['raw']['available_commands'],'Unavailable native command '+command)
    if verb=='choose':
        i=int(words[1])
        check(0<=i<60,'Historical seed-1 replay only certifies original choice coordinates')
        row=g['choice_list'][i]; screen=g['screen_type']
        if screen=='CARD_REWARD':
            c=g['screen_state']['cards'][i]
            check(c['uuid']==n['public_ui']['fields']['offered_cards'][i]['uuid'],'Different offered card')
            desc=dict(card=c['id'],upgrades=c['upgrades'],label=row)
        elif screen=='MAP':
            node=g['screen_state']['next_nodes'][i]
            check(row=='x='+str(node['x']),'Wrong public map column')
            desc={k:node[k] for k in ('x','y','symbol')}
        elif screen=='EVENT':
            o=g['screen_state']['options'][i]
            check(o['label'].lower()==row.lower() and not o['disabled'],'Wrong native dialog button')
            desc=dict(label=row)
        elif screen=='COMBAT_REWARD':
            desc={k:v for k,v in g['screen_state']['rewards'][i].items() if isinstance(v,(int,str))}
            desc['label']=row
        else: raise ValueError(f'Unreviewed native choice family {screen}')
        return dict(a189=110+i,verb=verb,slot=i,**desc)
    if verb=='play':
        hand=int(words[1])-1
        card=g['combat_state']['hand'][hand]
        check(card['uuid']==n['hand'][hand]['uuid'] and card['is_playable'],'Unbound native hand occurrence')
        slot=int(words[2]) if len(words)>2 else None
        check(card['has_target']==(slot is not None),'Target requirement changed')
        args=dict(hand=hand,card=card['id'],upgrades=card['upgrades'])
        if slot is not None:
            scope=ROW_ENCOUNTERS[g['floor']]
            check(scope[0]<=before.index<=scope[1] and n['act']==1 and n['room_class'].endswith('.MonsterRoom')
                  and tuple(m['id'] for m in n['monsters'])==scope[2]
                  and tuple(m['id'] for m in g['combat_state']['monsters'])==scope[2],'No certified target rows')
            enemy=n['monsters'][slot]
            check(not any(enemy[k] for k in ['half_dead','is_dead','escaped','is_dying','is_escaping']),'Absent target')
            args.update(target_object=enemy['id'],target_row=slot)
        a189=hand if slot is None else hand+10*(slot+1)
        actions=n['independent_legal_actions']
        if actions['status']=='complete':
            check(any(a['type']=='play' and a.get('card_index')==hand and a.get('target_slot')==slot and
                      a.get('object_uuid')==card['uuid'] for a in actions['semantic_actions']),'Native oracle disagreed')
        return dict(a189=a189,verb=verb,**args)
    check(len(words)==1 and verb in ('skip','proceed','end'),'Unreviewed native command')
    return dict(a189={'skip':177,'proceed':171,'end':170}[verb],verb=verb)


def compare(point,f,card_ids,*,include_powers=False):
    """Compare only public model cells. Unknown values and partial masks are reported separately."""
    g=point.game;n=point.payload;v=f.state.vector
    diffs={};matches=[]
    def eq(name,native,model):
        if native!=model:diffs[name]={'native':native,'model':model}
        else:matches.append(name)
    def model_card(value):
        return card_ids[int(value)-1] if value else None
    def cards(offset,count,width):
        return [[model_card(v[offset+i*width]),int(v[offset+i*width+1])] for i in range(count)]
    native_hp=[n['player']['hp'],n['player']['max_hp'],n['gold']]
    check(native_hp==[g['current_hp'],g['max_hp'],g['gold']],'Raw/public resources disagree')
    eq('hp_maxhp_gold',native_hp,list(v[:3]))
    eq('floor_act_ascension',[g['floor'],g['act'],g['ascension_level']],list(v[3:6]))
    eq('master_deck',[[c['id'],c['upgrades']] for c in g['deck']],cards(706,int(v[22]),2))
    screen=g['screen_type']
    expected_code={'EVENT':1,'MAP':5,'CARD_REWARD':10,'COMBAT_REWARD':2,'NONE':9,'GAME_OVER':None}[screen]
    if f.page.endswith('UNVERIFIED'):
        return matches,diffs,'unsupported_page'
    if expected_code:
        eq('screen',expected_code,v[6])
    if screen=='EVENT':
        label=g['choice_list']
        if label[0] in ('talk','leave'):
            expected_page='NEOW_TALK' if label[0]=='talk' else ['NEOW_CARD_LEAVE','NEOW_RESULT','GRID_RESULT']
            eq('dialog_phase',True,f.page==expected_page if isinstance(expected_page,str) else f.page in expected_page)
            eq('dialog_actions',[110],[i for i,b in enumerate(f.supported_actions) if b])
        else:
            for j,l in enumerate(label):
                bonus,cost,terms,a2,a3=expected(l,g['gold'])
                eq('offer_'+str(j),[9,bonus,cost,a2,a3,1],list(v[322+6*j:328+6*j]))
                bits,*totals=v[2970+9*j:2979+9*j]
                fields=('hp_loss','gold_cost','gold_gain','heal','max_hp_delta','damage_chance_percent','relic_chance_percent','card_count')
                eq('offer_terms_'+str(j),terms,{k:int(totals[t]) for t,k in enumerate(fields) if int(bits)&(1<<t)})
    elif screen=='CARD_REWARD':
        items=n['public_ui']['fields']['offered_cards']
        eq('offered_cards',[[c['id'],c['times_upgraded']] for c in items],cards(322+1,int(v[1769]),6))
    elif screen=='MAP':
        public=[(node['x'],ENUM['Room'][SYMBOLS[node['symbol']]]+1) for node in g['screen_state']['next_nodes']]
        shown=[(int(v[323+6*i]),int(v[324+6*i])) for i in range(64) if v[322+6*i]==7 and v[327+6*i]]
        eq('reachable_map_nodes',public,shown)
    elif screen=='NONE' and g.get('combat_state'):
        public_hand=n['hand']; raw=g['combat_state']
        eq('turn',n['turn'],v[902]+1)
        eq('energy',n['energy'],v[901])
        eq('player_block',n['player']['block'],v[900])
        eq('hand_order',[[c['id'],c['times_upgraded']] for c in public_hand],cards(1253,int(v[903]),6))
        for j,c in enumerate(public_hand):
            b=1253+6*j
            native_card=raw['hand'][j]
            check(native_card['uuid']==c['uuid'],'CM and captured hand occurrence differ')
            if f.state.state_version.endswith('+public-hand-cost-icons-v1') and n['stable_combat']:
                from experiments.public_hand_fees.comparison import hand_terms
                expected_hand,actual_hand=hand_terms(point,f,j)
            else:
                expected_hand=[native_to_backend_cost(c['id'],c['cost_for_turn']),
                               int(native_card['is_playable']),int(native_card['has_target'])]
                actual_hand=list(v[b+2:b+5])
            eq('hand_'+str(j)+'_cost_playable_target',expected_hand,actual_hand)
        enemies=n['monsters']
        check(tuple(m['id'] for m in enemies)==ROW_ENCOUNTERS[g['floor']][2],'Unreviewed encounter')
        eq('monster_count',len(enemies),sum(bool(v[993+52*j]) for j in range(5)))
        def powers(name,block,row,items):
            fields=BLOCKS[block]
            offset=fields['offset']+fields['width']*row
            data={p['id']:p['amount'] for p in items}
            for j,field in enumerate(fields['fields']):
                native=POWER_MAP.get(field['name'].removeprefix('status_')) if field['name'].startswith('status_') else None
                if native is not None:eq(name+'.'+native,data.get(native,0),v[offset+j])
        if include_powers:powers('player_power','player',0,n['player']['powers'])
        for j,m in enumerate(enemies):
            if include_powers:powers(f'monster_{j}_power','monsters',j,m['powers'])
            b=993+52*j; k=f'monster_{j}_'
            eq(k+'id',m['id'],MONSTER.get(int(v[b])))
            eq(k+'hp_maxhp_block',[m['hp'],m['max_hp'],m['block']],list(v[b+1:b+4]))
            if m['intent_visible']:
                eq(k+'intent',m['intent'],INTENT.get(int(v[b+7])))
                if m['intent'].startswith('ATTACK'):
                    eq(k+'damage_hits',[m['intent_display_damage'],m['intent_display_hits'] if m['intent_is_multi'] else 1],list(v[b+8:b+10]))
    elif screen=='COMBAT_REWARD':
        native_rows=[]
        for entry in n['public_ui']['fields']['rewards']:
            if entry['is_done'] or entry['ignore_reward']:continue
            kind=entry['type']
            native_rows.append([kind,int(entry['gold']+entry['bonus_gold']) if kind=='GOLD' else None])
        names={1:'REMEMBERED_CARD',3:'POTION',4:'GOLD',15:'CARD'}
        live=[]
        for j in range(64):
            k=322+6*j
            if v[k] and not (v[k]==1 and v[k+4]==1):
                live.append([names.get(int(v[k]),'UNKNOWN'),int(v[k+1]) if v[k]==4 else None])
        eq('visible_reward_rows',native_rows,live)
    elif screen=='GAME_OVER':
        eq('terminal',True,f.done)
    return matches,diffs,('public_state_mismatch' if diffs else None)


def first_combat_captures(primary,trace):
    entries=[]
    for p in primary:
        if p.game['screen_type']!='NONE' or p.game['floor'] in [e['floor'] for e in entries]:
            continue
        before,command,after=trace[p.index]
        def summary(pt):
            cs=pt.game['combat_state']
            native_intents=[m.get('intent') for m in pt.payload['monsters']]
            check(native_intents==[m.get('intent') for m in cs['monsters']], 'Raw/native intent disagreed')
            return dict(point=pt.name,capture=pt.capture_id,intents=native_intents,
                        native_admissible=pt.payload['decision_boundary']['admissible'],
                        ready_for_command=pt.snapshot['raw']['ready_for_command'])
        entries.append(dict(floor=p.game['floor'],arrival=summary(p),first_action_input=summary(before),
                            first_command=command,after_command=summary(after)))
    return entries


def run(factory, archive=None, *, preinput_intent=None,reward_arrival=None,multi_entry=None):
    primary,trace=load() if archive is None else archive
    actions=[target(p,cmd) for p,cmd,_ in trace]
    env=factory()
    start=primary[0]
    f=env.reset(start.game['seed'],ascension=start.game['ascension_level'],final_act=True)
    card_ids=tuple(sys.modules['sts_env'].CARD_IDS)
    rows=[]
    stop=None
    for i,point in enumerate(primary):
        width={POLICY_VERSION:189,action193.POLICY_VERSION:action193.ACTION_COUNT}.get(f.action_version)
        check(width is not None and len(f.supported_actions)==width,'Unknown or mismatched policy action version')
        matches,diffs,reason=compare(point,f,card_ids,include_powers=multi_entry is not None)
        row=dict(point=point.name,capture=point.capture_id,raw_sha256=point.snapshot['raw_hash'],
                 public_screen=point.game['screen_type'],model_page=f.page,engine_steps=f.engine_steps,
                 native_ready_for_command=point.snapshot['raw']['ready_for_command'],
                 native_decision_admissible=point.payload['decision_boundary']['admissible'],
                 matched=matches,differences=diffs)
        rows.append(row)
        if (preinput_intent is not None and reason=='public_state_mismatch' and i<len(trace)
                and trace[i][0] is point and len(diffs)==1
                and re.fullmatch(r'monster_\d+_intent',next(iter(diffs))) and not f.done
                and f.supported_actions[actions[i]['a189']]):
            additional=preinput_intent.match(point,trace[i][1])
            if additional is not None:
                newer,proof=additional
                post_matches,post_diffs,post_reason=compare(newer,f,card_ids,include_powers=multi_entry is not None)
                if preinput_intent.scope=='intent_display':
                    slot=int(proof['field'].split('[')[1].split(']')[0]); k=993+52*slot
                    actual=[INTENT.get(int(f.state.vector[k+7])),int(f.state.vector[k+8]),int(f.state.vector[k+9])]
                    if actual!=proof['settled_public_display']:
                        post_diffs['settled_public_display']={'native':proof['settled_public_display'],'model':actual}
                        post_reason='public_state_mismatch'
                    proof['model_public_display']=actual
                row['preinput_alignment']=dict(proof=proof,matched=post_matches,differences=post_diffs)
                reason=post_reason
        if (reward_arrival is not None and reason=='public_state_mismatch' and list(diffs)==['master_deck']
                and 0<i<len(trace) and trace[i][0] is not point):
            settled,cmd,_=trace[i]
            prior,pick,_=trace[i-1]
            proof=reward_arrival.match(point,prior,pick,settled,cmd)
            if proof is not None:
                post_matches,post_diffs,reason=compare(settled,f,card_ids,include_powers=multi_entry is not None)
                row['reward_arrival']=dict(proof=proof,matched=post_matches,differences=post_diffs)
        if (multi_entry is not None and reason=='public_state_mismatch' and 0<i<len(trace)
                and trace[i][0] is not point and all(re.fullmatch(r'monster_\d+_intent',k) for k in diffs)):
            settled,cmd,_=trace[i];prior,pick,_=trace[i-1]
            proof=multi_entry.match(point,prior,pick,settled,cmd,f)
            if proof is not None:
                post_matches,post_diffs,reason=compare(settled,f,card_ids,include_powers=True)
                row['exact_multi_entry']=dict(proof=proof,matched=post_matches,differences=post_diffs)
        if reason:
            stop=dict(at=point.name,reason=reason,model_gaps=list(f.action_gaps))
            if i<len(trace):
                stop.update(next_native_command=trace[i][1],next_native_target=actions[i])
        if stop or i==len(trace):break
        before,cmd,after=trace[i]
        if before is not point:
            matched,delta,reason=compare(before,f,card_ids,include_powers=multi_entry is not None)
            if reason:
                stop=dict(at=before.name,reason=reason,differences=delta)
                break
        job=actions[i]
        if not f.supported_actions[job['a189']]:
            stop=dict(at=before.name,reason='unsupported_public_action',command=cmd,target=job,model_gaps=list(f.action_gaps))
            break
        try:
            action_id=job['a189']
            if f.action_version==action193.POLICY_VERSION and job['verb']=='choose':
                action_id=action193.choice_action(job['slot'])
                check(action_id==job['a189'],'Old public choice label and requested coordinate disagree')
            f=env.step(action_id,frame_id=f.frame_id,action_version=f.action_version)
        except (RuntimeError,ValueError) as error:
            stop=dict(at=before.name,reason='dispatch_rejected',command=cmd,target=job,
                      error_type=type(error).__name__,message=str(error))
            break
        row.update(executed=cmd,target=job)
    return dict(archive=ROW_ARCHIVE_SHA256,indexed_primary_points=len(primary),settled_extra_points=3,
                indexed_commands=len(actions),trace_labels=actions,version=f.state.state_version,
                **({'action_version':f.action_version,'action_width':len(f.supported_actions)}
                   if f.action_version==action193.POLICY_VERSION else {}),
                native_first_combats=first_combat_captures(primary,trace),
                applied_actions=sum('executed' in r for r in rows),compared=rows,first_stop=stop,
                full_trajectory_passed=stop is None and len(rows)==len(primary),training_eligible=False)


if __name__=='__main__':
    import argparse
    from experiments.policy_setup_confirmation import CompactPolicySession as V3
    from experiments.policy_neow_cards.session import CompactPolicySession as V4
    from experiments.reward_relic_scope.combined import CompactPolicySession as V6
    from experiments.natural_policy_replay.preinput_intent import PreinputIntent
    from experiments.action193_grid import CompactPolicySession as A193
    cli=argparse.ArgumentParser()
    cli.add_argument('--version',choices=['v3','v4','v6','a193'],default='v6')
    cli.add_argument('--settlement',choices=['strict','single_field','intent_display','intent_display_reward','multi_entry'],default='strict')
    cli.add_argument('--output',type=Path)
    args=cli.parse_args()
    from experiments.natural_policy_replay.reward_arrival import RewardArrival
    from experiments.natural_policy_replay.multi_entry import MultiEntry
    plus_reward=args.settlement in ('intent_display_reward','multi_entry')
    mode=None if args.settlement=='strict' else PreinputIntent('intent_display' if plus_reward else args.settlement)
    arrival=RewardArrival(mode) if plus_reward else None
    multi=MultiEntry(arrival) if args.settlement=='multi_entry' else None
    result=run({'v3':V3,'v4':V4,'v6':V6,'a193':A193}[args.version],preinput_intent=mode,reward_arrival=arrival,multi_entry=multi)
    if args.output:
        args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(args.version,args.settlement,result['applied_actions'],result['first_stop'])
