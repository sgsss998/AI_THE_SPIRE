"""Repeat fixed 704 games from their exact v76 source process words."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....late_shops.courier.training import fixed704 as previous
from . import runner,batch,edition,geometry


def main(name,workers):
    module=previous.import_module(name);sig=module.interface_signature()
    with geometry.for_runtime(module):geometry.describe(sig)
    base_sig=edition.parent.interface_signature()
    root=previous.original.HERE/'regression'
    src=root/base_sig.state_sha256/'process-manifest.json'
    if previous.original.sha(src)!='d6edc4c023b74c8b6368aecdb6145ad2285cbe31962e2ad9be7449f17269726d':raise ValueError('Wrong fixed V76 registration')
    ref=previous.original.read(src)
    if ref['edition']!=edition.parent.__name__ or ref['interface']!=base_sig.metadata() or len(ref['jobs'])!=704:
        raise ValueError('Wrong fixed reference process registration')
    for i,j in enumerate(ref['jobs']):
        if i!=j['index'] or j['initial_words']!=previous.campaign.words(ref['process_master'],i):
            raise ValueError('Unregistered historic process words')
    report=dict(edition=name,reference_sha256=ref['reference_sha256'],interface=sig.metadata(),
                runner_sha256=previous.original.sha(Path(__file__)),source_manifest_sha256=previous.original.sha(src),
                runner_sources=batch.environment(name)['runner_sources'],process_master=ref['process_master'],jobs=ref['jobs'],historical_process_inputs='replayed the v76 signed development process words')
    folder=root/sig.state_sha256;folder.mkdir(exist_ok=True)
    dest=folder/'process-manifest.json'
    if dest.exists():
        if previous.original.read(dest)!=report:raise ValueError('Refuse to overwrite another registered fixed cohort')
    else:
        previous.atom(dest,previous.encoded(report))
    return bind(previous.main,play=runner.fixed_play,__file__=__file__)(name,workers)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__);cli.add_argument('--edition',default=batch.DEFAULT);cli.add_argument('--workers',type=int,default=2,choices=range(1,17))
    a=cli.parse_args();main(a.edition,a.workers)
