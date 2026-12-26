"""Use a controlled original Hexaghost boss room to independently generate and operate its loot."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ..registered_bowl_following import retail
from ..registered_looter_bowl import original as native
from .source import HERE, campaign

PATHS = {
    'leave': ['leave'],
    'first': ['ordinary', 'card', 'take0', 'potion', 'leave'],
    'second': ['card', 'take1', 'ordinary', 'leave'],
    'third': ['potion', 'card', 'take2', 'leave'],
    'skip': ['card', 'back', 'potion', 'drop0', 'leave'],
    'discard_during_pick': ['potion', 'card', 'drop0', 'take1', 'leave'],
    'try_use': ['potion', 'try0', 'card', 'try0', 'back', 'leave'],
}


def run(choice, stored_potion_control=False):
    path = HERE / 'LIVE_SOURCE.json'
    inp = campaign.read(path)
    if (inp['stats'][3:6] != [16, 1, 20] or inp['job']['index'] != 1504
            or inp['belt'] != [None, None]):
        raise ValueError('Unexpected encounter')
    streams = dict(inp['streams'])
    if stored_potion_control:
        streams['potion'] = inp['stored_at_pre_kill']['potion']
    plan = dict(seed=str(inp['job']['seed']), stats=inp['stats'], held=inp['held'],
                deck=inp['deck'], belt=inp['belt'], streams=streams, choices=PATHS[choice])
    def prepare(folder, display):
        (folder/'start').write_text(json.dumps(dict(plan, display=display)))
        return ['-Dr7.bowlpurse=' + str(folder)]
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        java, peer = folder / 'ReturnedPurse.java', folder / 'peer.py'
        code = retail.java_text(True)
        if code.count('"The Guardian"') != 2 or code.count('"TheGuardian"') != 1:
            raise ValueError('Parent retail boss harness changed')
        code = code.replace('"The Guardian"', '"Hexaghost"').replace('"TheGuardian"', '"Hexaghost"')
        code = retail.replace(code, 'AbstractDungeon.treasureRng=stream', 'AbstractDungeon.miscRng=stream(r.getAsJsonArray("misc"));AbstractDungeon.treasureRng=stream')
        code = retail.replace(code, 'end.add("treasure",words', 'end.add("misc",words(AbstractDungeon.miscRng));end.add("treasure",words')
        java.write_text(code)
        peer.write_text(retail.peer_text(True))
        record = native.run(inp['job']['seed'], 'hexaghost-1504-' + choice, [java], peer, prepare)
        record.update(fixture_inputs=campaign.sha(path), branch=choice, plan=PATHS[choice],
                      stored_potion_control=stored_potion_control,
                      controls_sha=campaign.sha(peer), fixture_sha=campaign.sha(java),
                      scope='Controlled original Act 1 boss victory, original loot and decisions; '
                            'the pre-kill Strike and fight opening do not replay the registered combat.')
    prefix = 'RETAIL_CONTROL_' if stored_potion_control else 'RETAIL_LIVE_'
    campaign.write(HERE / (prefix + choice + '.json'), record)
    print(choice, record['rows'][0]['options'], record['rows'][-1]['screen'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stored-potion-control', action='store_true')
    parser.add_argument('choices', nargs='+', choices=list(PATHS))
    args = parser.parse_args()
    for option in args.choices:
        run(option, args.stored_potion_control)
