"""Record complete new original games using a blank seed, then archive and replay each journal."""
from argparse import ArgumentParser
from ..registered_emerald_comparison import archive
from ..registered_rewards_and_guardian import originals
from . import edition,paired

def run(number):
    root=archive.campaign.files.HERE/'background_native/development'/f'random{number:02}'/'recording'
    if not (root/'RESULT.json').exists():
        originals.suite(edition,paired.HERE).record(number)
    native=archive.campaign.files.read(root/'RESULT.json')
    if native['status']!='natural_terminal':raise ValueError('Original recording still requires completion')
    archive.archive(number)
    paired.run(number)

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('number',nargs='+',type=int)
    for n in parser.parse_args().number:run(n)
