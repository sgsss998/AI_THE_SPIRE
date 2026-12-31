from argparse import ArgumentParser
from pathlib import Path
from ....awakened.retail import run as background
def run():
    p=ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    background.HERE=Path(__file__).resolve().parent;background.run(a.output)
if __name__=='__main__':run()
