"""Observe one unbroken process stream from paying the merchant through physical card gain."""
from concurrent.futures import ThreadPoolExecutor
from . import original

def run(task):
    index,repeat=task
    dest=original.HERE/'continuous'
    dest.mkdir(exist_ok=True)
    fixture=original.original.source.files.read(original.positions.HERE/f'POSITION_{index}.json')
    words=tuple(fixture['job']['process_rng']['initial_words'])
    original.run((index,True,repeat),folder=dest,words=words,continuous=True)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,[(idx,rep) for rep in (1,2) for idx in original.CASES]))
