"""Run every paired comparison and both prior waits on the same locally frozen source hash."""
from . import verify,prior_clocks,origin_check
if __name__=='__main__':
    verify.run();prior_clocks.run();origin_check.run()
