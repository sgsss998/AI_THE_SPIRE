"""Archive-only adjudication of one persistent Weak bit. No policy entry point or model admission."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from experiments.action193_grid import CompactPolicySession
from experiments.natural_policy_replay import replay
from experiments.natural_policy_replay.multi_entry import MultiEntry
from experiments.natural_policy_replay.preinput_intent import PreinputIntent, NATIVE_SESSION
from experiments.natural_policy_replay.reward_arrival import RewardArrival
from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import POLICY_VERSION, choice_action
from silent_env.native_compare import json_hash

HERE = Path(__file__).resolve().parent
MON = replay.BLOCKS['monsters']
START, WIDTH = MON['offset'], MON['width']
WEAK = START+next(i for i, field in enumerate(MON['fields']) if field['name']=='status_weak')
TAG = "archive-defeated-acid-slime-weak-audit-v1" + SUFFIX
FILES = {
    'native_payload.json':'a84043e17543136a214fc2e5f5c256d43ffd0de88053fbdcd6e7bfa2978bfdcc',
    'sim_state_audit_only.json':'a80b08f40210f5a7204196628bb98c14f641f85c5aca08dac5b66079e3bb1f8b',
    'native_sim_fields.json':'064012f31aeb1b30de191fbe39b6be3d8e6e39be8a171e3f60c224fe546e69e4',
    'bridge_snapshot.json':'ad6b50294725f9c26ae367e4d8aea2ce375071749613eec70bd6a979f43241f9',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bundle(primary):
    """Retain the frozen native observations, simulator audit and original per-field mismatch."""
    out = {}
    hashes = {name:sha256() for name in FILES}
    for i in range(57,68):
        point = primary[i]
        folder = replay.PILOT/'points'/point.name
        checked = {}
        for name,digest in hashes.items():
            data = (folder/name).read_bytes()
            digest.update(sha256(data).digest())
            checked[name] = json.loads(data)
        require(point.name == f'{i:04}' and checked['native_payload.json'] == point.payload
                and checked['bridge_snapshot.json'] == point.snapshot, 'Different archived observation')
        native = checked['native_sim_fields.json']['native_evidence']
        sim = checked['sim_state_audit_only.json']
        require(native['capture_id']==point.capture_id and native['bridge_raw_sha256']==point.snapshot['raw_hash']
                and point.snapshot['raw_hash']==json_hash(point.snapshot['raw']) and sim['policy_input'] is False,
                'Different source capture or storage boundary')
        out[i] = checked
    require({k:v.hexdigest() for k,v in hashes.items()} == FILES, 'Changed archive or historical mismatch')
    return out


def _supports(point, frame, native, sim, source):
    """Only this encounter with this identity and fully settled ordinary death is evidenced."""
    if not 59<=point.index<=66 or not point.capture_id.startswith(NATIVE_SESSION+':capture:'):
        return False
    n,g = point.payload, point.game
    b = n['decision_boundary']
    if not (frame.action_version==POLICY_VERSION and not frame.training_eligible and not frame.done
            and frame.page=='DELEGATED' and frame.state.state_version.endswith(SUFFIX)
            and source.engine_steps==frame.engine_steps and tuple(source.raw_base[START:START+2*WIDTH])
                ==frame.state.vector[START:START+2*WIDTH] and native==n
            and (g['seed'],g['floor'],g['screen_type'])==(1,3,'NONE')
            and point.snapshot['raw']['ready_for_command'] and n['stable_combat'] and n['stable_decision']
            and b['kind']=='COMBAT_WAIT' and b['admissible'] and b['history_safe'] and not b['reasons']):
        return False
    q=b['diagnostics']
    if q['phase']!='WAITING_ON_USER' or q['room_phase']!='COMBAT':
        return False
    if any(q[k] for k in ('action_queue_size','pre_turn_queue_size','card_queue_size','monster_queue_size',
                            'using_card','end_turn_queued','input_pending','turn_has_ended','popup_open','screen_up')):
        return False
    if len(n['monsters'])!=2 or len(g['combat_state']['monsters'])!=2:
        return False
    dead,live=n['monsters']
    cm=g['combat_state']['monsters']
    if ([x['id'] for x in (dead,live)]!=['AcidSlime_S','SpikeSlime_M']
            or [x['id'] for x in cm]!=['AcidSlime_S','SpikeSlime_M']
            or dead['class']!='com.megacrit.cardcrawl.monsters.exordium.AcidSlime_S'
            or not dead['is_dead'] or not dead['is_dying'] or dead['hp']!=0 or dead['max_hp']!=13
            or dead['intent_visible'] or dead['powers'] or any(dead[k] for k in ('half_dead','escaped','is_escaping'))
            or live['hp']<=0 or any(live[k] for k in ('is_dead','is_dying','half_dead','escaped','is_escaping'))
            or cm[0]['current_hp']!=0 or cm[0]['powers'] or cm[0]['is_gone'] is not True or cm[0]['half_dead']
            or cm[1]['is_gone'] or cm[1]['current_hp']!=live['hp']):
        return False
    legal=n['independent_legal_actions']
    if 'play' not in legal['known_domains'] or not legal['boundary']['admissible'] or any(
            a.get('target_slot')==0 for a in legal['semantic_actions'] if a['type']=='play'):
        return False
    battle=sim['battle']
    if (not sim['in_battle'] or battle['order']!=[0,1] or len(battle['monsters'])!=2
            or [m['id'] for m in battle['monsters']]!=['ACID_SLIME_S','SPIKE_SLIME_M']):
        return False
    m=battle['monsters'][0]
    if (m['hp']!=0 or m['half_dead'] or not m['gone'] or m['powers']!=[['WEAK',1]]):
        return False
    v=frame.state.vector
    if (list(v[START+1:START+10])!=[0,13,0,1,0,0,0,0,0]
            or replay.MONSTER.get(v[START])!=dead['id'] or replay.MONSTER.get(v[START+WIDTH])!=live['id']
            or v[START+WIDTH+1]!=live['hp'] or v[START+WIDTH+6]!=1
            or v[WEAK]!=1 or any(v[k] for k in range(START+10,START+WIDTH) if k!=WEAK)
            or any(frame.supported_actions[i] for i in (*range(10,20),*range(75,80)))):
        return False
    return True


def allowed(point, frame, native, sim, source):
    try:
        return _supports(point, frame, native, sim, source)
    except (KeyError, IndexError, TypeError, AttributeError):
        return False


class _ArchiveComparison:
    """Compare the active A193 session only on the original archived action sequence."""
    def __init__(self, archive, files, normalize):
        self.primary,self.trace=archive
        self.files=files
        self.normalize=normalize
        self.session=CompactPolicySession()
        self.position=0
        self.points=[]

    def reset(self,seed,*,ascension,final_act):
        require((seed,ascension,final_act)==(1,20,True),'Only the archived run')
        self.current=self.session.reset(seed,ascension=ascension,final_act=final_act)
        return self.current

    def step(self,action_id,*,frame_id,action_version):
        before,cmd,_=self.trace[self.position]
        recorded=replay.target(before,cmd)
        expected=choice_action(recorded['slot']) if recorded['verb']=='choose' else recorded['a189']
        require(action_version==self.current.action_version==POLICY_VERSION and frame_id==self.current.frame_id
                and action_id==expected,'Different action, source or frame')
        self.current=self.session.step(action_id,frame_id=frame_id,action_version=action_version)
        self.position+=1
        if self.position not in self.files:
            return self.current
        c=self.current
        p=self.primary[self.position]
        frozen=self.files[self.position]
        ids=self.session._source._backend.CARD_IDS
        _,raw_diffs,_=replay.compare(p,c,ids,include_powers=True)
        historical=[r['field'] for r in frozen['native_sim_fields.json']['fields'] if r['status']=='mismatch']
        entry=dict(point=p.name,capture=p.capture_id,raw_differences=raw_diffs,
                   historical_mismatches=historical,changed_indices=[])
        self.points.append(entry)
        if self.position==67:
            return c
        n=p.payload
        weak=lambda m:[x['amount'] for x in m['powers'] if x['id']=='Weakened']
        d,l=n['monsters']
        entry.update(dead_hp=d['hp'],native_dead=d['is_dead'],native_intent_visible=d['intent_visible'],
                     native_weak=weak(d),raw_model_weak=int(c.state.vector[WEAK]),
                     live_hp=l['hp'],live_weak=weak(l),live_display_damage=l.get('intent_display_damage'),
                     player_hp=n['player']['hp'],player_block=n['player']['block'],turn=n['turn'],
                     public_row_retained=[m['id'] for m in p.game['combat_state']['monsters']],
                     cm_dead_slot_gone=p.game['combat_state']['monsters'][0]['is_gone'],
                     native_play_targets=sorted({a['target_slot'] for a in n['independent_legal_actions']['semantic_actions']
                         if a['type']=='play' and a.get('target_slot') is not None}),
                     model_targetable=[int(c.state.vector[START+6]),int(c.state.vector[START+WIDTH+6])],
                     model_live_weak=int(c.state.vector[WEAK+WIDTH]),
                     model_live_damage=int(c.state.vector[START+WIDTH+8]))
        valid=allowed(p,c,frozen['native_payload.json'],frozen['sim_state_audit_only.json']['state'],self.session._source._current)
        if not valid or not self.normalize:
            return c
        values=list(c.state.vector)
        values[WEAK]=0
        entry['changed_indices']=[i for i,(x,y) in enumerate(zip(values,c.state.vector,strict=True)) if x!=y]
        require(entry['changed_indices']==[WEAK], 'Unexpected model difference')
        # This ephemeral object is only passed to the archival comparator. Dispatch always uses self.current.
        audit=replace(c,state=replace(c.state,vector=tuple(values),state_version=TAG))
        entry['audit_view_differences']=replay.compare(p,audit,ids,include_powers=True)[1]
        return audit


def verify(archive=None):
    arc=replay.load() if archive is None else archive
    files=bundle(arc[0])
    def execute(normalize):
        audit=_ArchiveComparison(arc,files,normalize)
        mode=PreinputIntent('intent_display')
        arrival=RewardArrival(mode)
        return audit,replay.run(lambda:audit,arc,preinput_intent=mode,reward_arrival=arrival,multi_entry=MultiEntry(arrival))
    _,raw=execute(False)
    audit,result=execute(True)
    require(raw['first_stop']['at']=='0059' and raw['applied_actions']==59,'Raw comparison changed')
    require(result['first_stop'] is None and (result['applied_actions'],len(result['compared']))==(82,83),
            'Source-bound view did not reach the actual terminal receipt')
    check=[r for r in audit.points if r['changed_indices']]
    require([r['point'] for r in check]==[f'{i:04}' for i in range(59,67)],'Unexpected certified interval')
    require(all(r['raw_differences']=={'monster_0_power.Weakened':{'native':0,'model':1}}
                and 'monsters[0].powers.ids' in r['historical_mismatches'] and not r['audit_view_differences']
                for r in check),'Additional discrepancy in the affected observations')
    return dict(run='compact_native_004',seed=1,source_sha256=FILES,model_action_version=POLICY_VERSION,
                raw_model_state_version=audit.current.state.state_version,comparison_only_view=TAG,
                training_eligible=False,live_launches=0,raw_first_stop=raw['first_stop'],stopped_at=result['first_stop'],
                existing_settlements={key:[r['point'] for r in result['compared'] if key in r] for key in
                                      ('preinput_alignment','reward_arrival','exact_multi_entry')},
                commands_continuously_compared=result['applied_actions'],compared_primary=len(result['compared']),
                death_frames=audit.points)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
