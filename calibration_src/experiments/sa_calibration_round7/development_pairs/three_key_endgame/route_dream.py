from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import continue_route,dream_edition
def run(src,out,boss,width=350,keep=34,styles=5,salt=11,cut=None):
    return _local_dependencies(continue_route.run,edition=dream_edition)(src,out,boss,width,keep,styles,salt,cut,20)
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
