from time import monotonic,sleep
from . import paired,original,on_a39
if __name__=='__main__':
    for i in (4568,6058):
        until=monotonic()+1200;folder=original.HERE/'later'
        while not any(folder.glob(f'ORIGINAL_{i}*')):
            if monotonic()>until:raise TimeoutError(i)
            sleep(4)
        paired.run(i,on_a39,'later')
