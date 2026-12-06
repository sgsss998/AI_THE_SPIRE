from time import monotonic,sleep
from . import native
def run():
    wait=native.HERE.parent/'registered_round21_wake/ORIGINAL_shield_4.json.gz'
    until=monotonic()+3600
    while not wait.is_file():
        if monotonic()>until:raise RuntimeError('Missing second Lagavulin control')
        sleep(5)
    for choice in ('use','discard'):
        if not (native.HERE/f'ORIGINAL_{choice}.json.gz').exists():native.run(choice)
if __name__=='__main__':run()
