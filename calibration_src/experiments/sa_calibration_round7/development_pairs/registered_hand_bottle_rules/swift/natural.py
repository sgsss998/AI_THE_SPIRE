from ..bark import natural,receipts
from .. import source
from . import edition,geometry
one=natural.bind(natural.one,edition=edition,geometry=geometry,build=receipts.build)
def registered(c):return one(c)
if __name__=='__main__':
    import sys
    from concurrent.futures import ProcessPoolExecutor
    cases=source.cases()
    selected=[cases[int(i)] for i in sys.argv[1:]] if sys.argv[1:] else list(cases.values())
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(registered,selected))

