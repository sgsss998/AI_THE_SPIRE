from time import sleep,monotonic
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import exact
ROOM=exact.original.HERE/'energy'
def run():
    deadline=monotonic()+1800
    while not ((exact.ROOM/'ORIGINAL_5886.json').is_file() or (exact.ROOM/'ORIGINAL_5886_diagnostic.txt').is_file()):
        if monotonic()>deadline:raise RuntimeError('The preceding retail roster has not finished')
        sleep(5)
    for i in (6362,5809):
        try:bind(exact.run,ROOM=ROOM)(i,True)
        except RuntimeError as ex:
            p=exact.Path(str(ex))
            if p.is_file():(ROOM/f'ORIGINAL_{i}_diagnostic.txt').write_bytes(p.read_bytes())
            print(i,str(ex),flush=True)
if __name__=='__main__':run()
