"""Capture the next full public route and its actual ordered physical reward."""
from pathlib import Path
from ..registered_ectoplasm_next_fight import source as prior

HERE = Path(__file__).resolve().parent
files = prior.files

def run():
    path = prior.HERE / 'FOLLOWING_5965.json'
    data = files.read(path)
    before, after = data['before'], data['after']
    assert len(data['actions']) == 345 and before['stats'][3] == 20
    assert before['last']['rank'] == 1 and before['actors'][0]['id'] == 'SHELLED_PARASITE'
    out = dict(index=5965, job=data['job'], inputs=data['actions'], pre=before['physics'],
               post=after['physics'], before=before, after=after, physical=data['physical'],
               post_streams=after['streams'], source=files.sha(path), source_route=data['route'])
    files.write(HERE / 'INPUT_5965.json', out)

if __name__ == '__main__':
    run()
