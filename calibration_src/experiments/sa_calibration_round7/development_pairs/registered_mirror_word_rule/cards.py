"""Verify each physical card and the occupied-belt alternatives in four actual Mirror shops."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from . import matrix
from ..registered_mirror_presentation import original as visual

def with_drop():
    base=visual.original;shop=base.source
    def run(seed,label,java,peer,prepare):
        code=peer.read_text()
        marker="                if len(rows)==2:\n                    if page not in ('COMBAT_REWARD','GRID'):continue"
        assert code.count(marker)==1
        branch="""                if len(rows)==2 and page=='GRID' and 'potion' in commands and state['belt'][0][2]:
                    cmd='potion discard 0'
                elif len(rows)==3 and rows[-1].get('cmd')=='potion discard 0':
                    if page!='GRID' or state['belt'][0][0]!='Potion Slot':continue"""
        with TemporaryDirectory() as t:
            driver=Path(t)/'peer.py';driver.write_text(code.replace(marker,branch))
            return shop.live.run(seed,label+'-drop-bottle',java,driver,prepare)
    source=SimpleNamespace(**dict(vars(shop),live=SimpleNamespace(run=run)))
    return base.bind(visual.run,original=SimpleNamespace(**dict(vars(base),source=source)))

def take(task):
    i,slot,drop=task
    output=matrix.HERE/('discard' if drop else 'all_cards')/str(i)
    output.mkdir(exist_ok=True,parents=True)
    words=matrix.files.read(matrix.original.HERE/f'MODEL_{i}.json')['natural_words']
    (with_drop() if drop else visual.run)((i,True,1),selection=slot,words=words,folder=output,allow_upgrade=True,continuous=True)

def main():
    cli=ArgumentParser(description=__doc__);cli.add_argument('target',choices=('discard','cards'));cli.add_argument('--workers',type=int,default=2)
    options=cli.parse_args()
    if options.target=='discard':
        tasks=[(i,visual.CASES[i],True) for i in (4101,4948,5748)]
    else:
        tasks=[(i,slot,False) for i in visual.CASES for slot in range(len(matrix.files.read(matrix.original.HERE/f'MODEL_{i}.json')['copies']))]
    with ThreadPoolExecutor(options.workers) as pool:list(pool.map(take,tasks))
if __name__=='__main__':main()
