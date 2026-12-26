from time import sleep,monotonic
from . import complete_original as source
if __name__=='__main__':
    end=monotonic()+1800
    while not (source.source.HERE/'ORIGINAL_6545_110_172.json').is_file():
        if monotonic()>end:raise TimeoutError('Waiting for original three-body route')
        sleep(4)
    source.run(4704,True)
