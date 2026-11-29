from .source import *
from .candidate import wrap
def run():
    module=wrap(parent)
    for case,game,job in jobs():
        n=case['partial_menus'][0]['index'];e,s,f=replay(module,job,game['actions'][:n])
        a=70 if job['seed']==4000064 else 80
        for action in [111,a,179,110,172,170]:
            print(job['seed'],action,f.page,legal(f),f.action_gaps,f.state.vector[3173:3180],f.state.vector[991],flush=True)
            f=step(s,f,action)
        print(f.page,legal(f),f.state.vector[991],flush=True)
if __name__=='__main__':run()
