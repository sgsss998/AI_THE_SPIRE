from .plan import HERE
from ..from_neow.original import run

if __name__=='__main__':
    if (HERE/'ELITE_NATURAL.json').exists():raise ValueError('Preserve existing original run')
    run(HERE/'PLAN.json')
