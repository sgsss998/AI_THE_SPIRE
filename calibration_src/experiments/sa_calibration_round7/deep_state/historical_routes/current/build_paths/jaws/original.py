"""Launch the isolated original game and preserve each real observation."""
from argparse import ArgumentParser
from pathlib import Path
from ...awakened.retail import run as original
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    original.HERE=Path(__file__).resolve().parent
    original.run(args.output)
