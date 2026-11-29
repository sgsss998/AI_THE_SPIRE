import shutil,sys
from .plan import HERE
from .original import run
if __name__=='__main__':
    name=sys.argv[1] if len(sys.argv)>1 else 'bound_grid'
    dest=HERE/name;dest.mkdir(exist_ok=True)
    path=dest/'PLAN.json'
    if (dest/'ELITE_NATURAL.json').exists():raise ValueError('Use a new result folder to preserve the previous real launch')
    shutil.copyfile(HERE/'PLAN.json',path)
    run(path)
