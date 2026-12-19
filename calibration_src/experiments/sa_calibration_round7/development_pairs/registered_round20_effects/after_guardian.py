"""Serialize original processes while the preceding full-game Guardian control finishes."""
from time import sleep,monotonic
from . import native
def run():
    last=native.HERE.parent/'registered_louse_dagger_turn/ORIGINAL_guardian_6.json.gz'
    until=monotonic()+3600
    while not last.is_file():
        if monotonic()>until:raise RuntimeError('The preceding Guardian control did not finish')
        sleep(5)
    for name in ('draw','spores','remove_spores'):
        path=native.HERE/f'RETAIL_{name}.json.gz'
        if not path.exists():native.run(name)
if __name__=='__main__':run()
