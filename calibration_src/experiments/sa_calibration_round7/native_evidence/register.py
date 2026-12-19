"""Seal and register a candidate using the same edition and evidence rules that run the held-out games."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..seven_runner import register as old
from . import campaign as runner,gate

seal=bind(old.seal,runner=runner,wide_gate=gate)
register=bind(old.register,runner=runner)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("seal","register"))
    for name in ("suite","freeze","dossier","release","mapping","folder"):
        cli.add_argument("--"+name,type=Path,required=name in ("suite","freeze"))
    cli.add_argument("--commit");cli.add_argument("--cap",type=int,default=2000)
    a=cli.parse_args();root=old.campaign.HERE.parents[1]
    if a.mode=="seal":
        if not all((a.dossier,a.release,a.commit,a.mapping)):cli.error("Expected the development docket and source mapping")
        seal(root,a.suite,a.dossier,a.release,a.commit,a.mapping,a.freeze)
    else:
        if not a.folder:cli.error("Expected a fresh registered cohort directory")
        register(root,a.suite,a.freeze,a.folder,a.cap)
