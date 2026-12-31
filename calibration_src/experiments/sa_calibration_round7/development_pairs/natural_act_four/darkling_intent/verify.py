"""Re-run the entire signed victory on two actual public sessions and compare both Darkling encounters."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from experiments.ordinary_reward_hooks193.audit import RETAIL, dump
from .. import arena, cultist_blast
from ....deep_state.natural import run as natural
from . import candidate

HERE = Path(__file__).resolve().parent
SEED = 991784430


def battle_frames(tag):
    data = {}
    path = arena.HERE / f'original-inputs-{SEED}-{tag}.jsonl.raw.gz'
    with gzip.open(path, 'rt') as stream:
        for line in stream:
            r = json.loads(line)
            game = r['source']['game_state']
            actors = game.get('combat_state', {}).get('monsters', [])
            if actors and all(m['id'] == 'Darkling' for m in actors):
                data[r['step']] = [[m['current_hp'], m['max_hp'], m['move_id'], m['intent'], m['move_adjusted_damage'], m['move_hits']] for m in actors]
    return data, sha256(path.read_bytes()).hexdigest()


def run(include_direct=False):
    tags = ['heart-full', 'original-complete'] + (['uninterrupted'] if include_direct else [])
    original, digest = battle_frames(tags[0]); hashes = {tags[0]: digest}
    for tag in tags[1:]:
        rows, digest = battle_frames(tag)
        assert rows == original, tag
        hashes[tag] = digest
    assert original[488][0][4:] == [11, 2] and original[488][2][4:] == [11, 2]
    assert original[565][2][4:] == [9, 2]
    native = dump(('monsters.beyond.Darkling',))['monsters.beyond.Darkling']
    action = native['takeTurn()V']; getter = native['getMove(I)V']
    assert any('DamageAction.<init>' in x for x in action)
    assert any('setMove' in x and 'IIZ' in x for x in getter)
    route = json.loads((arena.HERE / 'ACT4_FURTHEST.json').read_bytes()); actions = route['actions']
    assert len(actions) == 837 and route['ending']['won']
    runtime = candidate.wrap(cultist_blast)
    parent = cultist_blast.make_session(); child = runtime.make_session()
    before = parent.reset(SEED, ascension=20, final_act=True); after = child.reset(SEED, ascension=20, final_act=True)
    corrected = []; attacks = Counter(); denied = 0
    for step in range(len(actions) + 1):
        old, new = before.state.vector, after.state.vector
        assert len(old) == len(new) == 3652 and before.supported_actions == after.supported_actions and len(after.supported_actions) == 224
        changed = {i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a != b}
        expected = set()
        if step in original:
            for pos, (hp, max_hp, move, intent, damage, hits) in enumerate(original[step]):
                ix = candidate.BASES[pos]
                assert new[ix:ix+3] == (candidate.MONSTER, hp, max_hp)
                if hp <= 0 or (intent == 'DEBUG' and damage == -1):
                    denied += 1; continue
                if intent == 'ATTACK' or (intent == 'DEBUG' and damage >= 0):
                    attacks[move] += 1
                    assert list(new[ix+8:ix+10]) == [damage, hits], (step,pos,move,new[ix+8:ix+10],damage,hits)
                    if old[ix+9] != hits:
                        assert hits == 2 and old[ix+9] == 1 and move == 1
                        expected.add(ix+9)
                        corrected.append(dict(step=step, floor=int(new[3]), slot=pos, coordinate=ix+9, old_hits=1, original_hits=hits, per_hit_damage=damage))
        assert changed == expected, (step,changed,expected)
        if step < len(actions):
            a = actions[step]; assert after.supported_actions[a]
            before = natural.step(parent,before,a); after=natural.step(child,after,a)
    assert after.done and tuple(after.state.vector[:5]) == (31,66,74,56,4)
    assert {r['floor'] for r in corrected} == {35,41} and len(set(r['step'] for r in corrected)) == 16
    name='THREE_ORIGINALS.json' if include_direct else 'RESULT.json'
    report=dict(sim_parent=cultist_blast.interface_signature().state_sha256,sim_candidate=runtime.interface_signature().state_sha256,
            original_game=RETAIL,original_sources=hashes,ordinary_seed=SEED,matched_public_actions=837,all_frames_compared=838,
            full_state_size=3652,full_action_size=224,original_darkling_combat_states=len(original),original_attack_counts=dict(attacks),
            non_attack_or_unavailable_dead_rows=denied,changed_frames=len(set(r['step'] for r in corrected)),changed_rows=len(corrected),
            changed=corrected,original_method_hashes={n:sha256('\n'.join(rows).encode()).hexdigest() for n,rows in [('Darkling.takeTurn', action),('Darkling.getMove',getter)]},
            terminal={'heart_victory':True,'health':31,'maximum':66,'gold':74})
    (HERE/name).write_text(json.dumps(report,indent=2)+'\n');print(report['sim_candidate'],len(corrected),len(original),dict(attacks),flush=True)


if __name__=='__main__':run('--direct' in sys.argv)
