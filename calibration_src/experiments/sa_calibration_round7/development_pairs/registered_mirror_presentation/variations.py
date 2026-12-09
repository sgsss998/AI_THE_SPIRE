"""Test copied attacks versus curses, and change the registered process input independently."""
from concurrent.futures import ThreadPoolExecutor
from . import original

def run(task):
    index, pick, stream = task
    position = original.original.source.files.read(original.positions.HERE / f'POSITION_{index}.json')
    words = original.mirror_trace.WORDS if stream == 'shared' else tuple(position['job']['process_rng']['initial_words'])
    dest = original.HERE / stream
    dest.mkdir(exist_ok=True)
    original.run((index, True, 1), selection=pick, words=words, folder=dest, allow_upgrade=index==4101)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run, [(i,j,stream) for i,j in [(4101,1),(4101,5),(4948,1),(4948,0)] for stream in ('shared','registered')]))
