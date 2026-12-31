from pathlib import Path
from tempfile import TemporaryDirectory
from ...deep_state.historical_routes.current.awakened.retail import run as offscreen
HERE=Path(__file__).resolve().parent
def run(hp):
    out=HERE/f'original-hp{hp}.json.gz'
    if out.exists():return
    with TemporaryDirectory() as temp:
        d=Path(temp);(d/'FixtureAwakened.java').write_text((HERE/'FixtureAwakened.java').read_text().replace('STARTING_HP',str(hp)))
        (d/'peer.py').write_text((HERE/'peer.py').read_text().replace('START=3',f'START={hp}'))
        offscreen.HERE=d;offscreen.run(out)
if __name__=='__main__':
    for hp in (3,7):run(hp)
