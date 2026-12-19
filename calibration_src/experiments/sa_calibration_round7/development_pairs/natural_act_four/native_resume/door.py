import sys
from . import run
if __name__=='__main__':run.run(*sys.argv[1:4],int(sys.argv[4]),run.HERE/'door_peer.py')
