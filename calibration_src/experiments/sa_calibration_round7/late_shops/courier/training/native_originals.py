from argparse import ArgumentParser
from pathlib import Path
from .... import campaign as files,courier_process_sales as edition
from . import compare
HERE=Path(__file__).parent
def capture(i):
    folder=files.HERE/'background_native/development'/f'random0{i}/recording'
    dest=HERE/'originals'/f'random0{i}';dest.mkdir(parents=True,exist_ok=True)
    compare.run(folder,edition.__name__,dest)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('indexes',nargs='+',type=int);args=p.parse_args()
    for i in args.indexes:capture(i)
