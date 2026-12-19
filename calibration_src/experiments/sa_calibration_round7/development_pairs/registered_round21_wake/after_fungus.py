from time import sleep,monotonic
from . import native
def run():
    wait=native.HERE.parent/'registered_round20_effects/RETAIL_remove_spores.json.gz'
    until=monotonic()+3600
    while not wait.is_file():
        if monotonic()>until:raise RuntimeError('Missing final fungus control')
        sleep(5)
    for delta in (0,4):
        if not (native.HERE/f'ORIGINAL_shield_{delta}.json.gz').exists():native.run(delta)
if __name__=='__main__':run()
