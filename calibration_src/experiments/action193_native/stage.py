"""Install the opt-in native transport only inside a reserved, unstarted experiment instance."""
from pathlib import Path
from hashlib import sha256
import json
import os
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
PINNED={
    'src/core/action.py':'93deb0efa6235ec645d756146b7a0dac6929416ffa5e03f5f5a33cdd8261cee0',
    'src/core/action_rules.py':'84963b8822719d9f3800db4a3a3883e8cd6a57732855ba514607d0a4d0257c93',
    'src/core/live_transport.py':'d3d56045fba00a5ebf46e618fafcf253e47a576481b3f07f40ab2b937e165c34',
    'scripts/validation_bridge.py':'33ff19a5849aafa102b990b4cd94e4bcf070fd1994da3239bcd1d033ba3dd0fa'}
IMPORT=f"import sys\nsys.path.insert(0,{str(ROOT/'src')!r})\nsys.path.insert(0,{str(ROOT)!r})\n"
BASE=ROOT/'native_runtime/compact_native_004/transport_snapshot'
DELTAS={'src/core/action.py':[
 ('ACTION_CONTRACT_VERSION = "communicationmod-189-v3"',IMPORT+'from silent_env.action193 import NATIVE_VERSION as ACTION_CONTRACT_VERSION, CHOICE_COUNT, ACTION_COUNT, choice_action, choice_slot'),
 ('MAX_CHOICES = 60','MAX_CHOICES = CHOICE_COUNT'),
 ('ACTION_CHOOSE_END = ACTION_CHOOSE_START + MAX_CHOICES','ACTION_CHOOSE_END = ACTION_CHOOSE_START + 60'),
 ('ACTION_SPACE_SIZE = ACTION_UNCHOOSE_START + MAX_HAND_SIZE','ACTION_SPACE_SIZE = ACTION_COUNT'),
 ('return int(ACTION_CHOOSE_START + choice)','return choice_action(choice)'),
 ('        if action_id >= ACTION_UNCHOOSE_START:', '        if action_id >= 189:\n            return cls.choose_by_index(choice_slot(action_id))\n        if action_id >= ACTION_UNCHOOSE_START:')],
 'src/core/action_rules.py':[
 ('def legal_action_ids(raw_response: Mapping) -> List[int]:',
  'def legal_action_ids(raw_response: Mapping) -> List[int]:\n    state=(raw_response.get("game_state") or {}) if isinstance(raw_response, Mapping) else {}\n    screen=state.get("screen_state") or {}\n    if len(state.get("choice_list") or [])>60 or (state.get("screen_type")=="GRID" and len(screen.get("cards") or [])>60):\n        raise UnsupportedActionState("Wide page requires a same-capture NativeGridTransport mask")'),
 ('An explicit 189-entry mask','An explicit 193-entry narrow-screen mask')],
 'src/core/live_transport.py':[
 ('                if before is None or action_id not in legal_action_ids(before.raw):',
  '                proof=wire_proof(before,self.runtime_root,action_id) if before is not None else None\n                if before is None or (proof is None and action_id not in legal_action_ids(before.raw)):'),
 ('from .action_rules import legal_action_ids','from .action_rules import legal_action_ids\nfrom .action import ACTION_CONTRACT_VERSION\nfrom .grid193 import wire_proof'),
 ('request.update(action_id=action_id, semantic=semantic_action(action), command=command,',
  'request.update(action_id=action_id, action_version=ACTION_CONTRACT_VERSION, grid193_proof=proof, semantic=semantic_action(action), command=command,')],
 'scripts/validation_bridge.py':[
 ('                if self.latest is None or action_id not in legal_action_ids(self.latest.raw):',
  '                if self.latest is None or (request["grid193_proof"] is None and action_id not in legal_action_ids(self.latest.raw)):'),
 ('from src.core.action import Action','from src.core.action import Action, ACTION_CONTRACT_VERSION\nfrom src.core.grid193 import wire_proof'),
 ('                action, command = policy_action(action_id, request.get("semantic"))',
  '                if request.get("action_version") != ACTION_CONTRACT_VERSION or "grid193_proof" not in request:\n                    raise TransportError("Explicit A193 native version and frame capability required")\n                if self.latest is None or wire_proof(self.latest,self.runtime_root,action_id) != request["grid193_proof"]:\n                    raise TransportError("A193 native selection occurrence differs")\n                action, command = policy_action(action_id, request.get("semantic"))')]}


def digest(data):
    return sha256(data).hexdigest()


def rendered(rel):
    original=(BASE/rel).read_bytes()
    if digest(original)!=PINNED[rel]:raise ValueError('Frozen legacy source differs')
    text=original.decode()
    for old,new in DELTAS.get(rel,[]):
        if text.count(old)!=1:raise ValueError('Missing or ambiguous audited source block')
        text=text.replace(old,new)
    return text.encode()


def stage(name):
    if not re.fullmatch(r'compact_fixture_grid193_(upgrade|remove)_\d{3}',name):
        raise ValueError('Only A193 reserved fixture instances')
    dest=ROOT/'native_runtime'/name
    if (dest/'process.json').exists() or (dest/'bridge/active_session.json').exists():
        raise ValueError('Refusing to modify an already-launched transport')
    config=dest/'target.json'
    orig=config.read_bytes()
    data=json.loads(orig)
    if not (dest/'fixture_reservation.json').is_file() or data['fixture_mode'] is not True:
        raise ValueError('Missing isolated fixture reservation')
    updates={}
    for rel in PINNED:
        path=dest/'transport_snapshot'/rel
        if digest(path.read_bytes())!=PINNED[rel]:raise ValueError('Transport already changed')
        content=rendered(rel)
        if content!=path.read_bytes():updates[path]=content
    scoped=dest/'transport_snapshot/src/core/grid193.py'
    if scoped.exists():raise ValueError('Refusing to replace another in-instance proof implementation')
    updates[scoped]=(HERE/'grid.py').read_bytes()
    for path,content in updates.items():
        key=str(path.relative_to(dest))
        data['files'][key]=dict(sha256=digest(content),legacy_sha256=PINNED.get(str(path.relative_to(dest/'transport_snapshot'))),
                                source='experiments/action193_native/stage.py')
    data['native_action_version']='communicationmod-193-v1'
    receipt=dest/'a193_source_before.json'
    if receipt.exists():raise ValueError('Already staged')
    receipt.write_bytes(orig)
    for path,content in updates.items():
        tmp=path.with_suffix('.a193.tmp');tmp.write_bytes(content);os.replace(tmp,path)
    tmp=config.with_suffix('.a193.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');os.replace(tmp,config)
    return sorted(str(p.relative_to(dest)) for p in updates)


if __name__=='__main__':print(stage(sys.argv[1]))
