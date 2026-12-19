"""Apply one branch in an independent restored retail encounter using the pinned seven-body fixture."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_dagger_boundary import original as baseline
from ... import campaign

HERE=Path(__file__).resolve().parent
def run(label,commands):
    def local_run(seed,description,sources,peer,prepare):
        text=(HERE/'native_peer.py').read_text()
        click=any(c.startswith(('replace ','undo')) for c in commands)
        if click:
            sources=[*sources,HERE.parent/'act_four_edits/rebirth/PickerClick.java']
            base_prepare=prepare
            def prepare(root,display):
                return [*base_prepare(root,display),'-Dspire.r7.picker='+str(root)]
            text=text.replace("if cmd.startswith('choose ') and", "if cmd.startswith(('choose ','replace ','undo')) and")
            text=text.replace("if cmd.split()[0] not in rights:continue", "if cmd.split()[0] not in ('replace','undo') and cmd.split()[0] not in rights:continue")
            text=text.replace("print(cmd,flush=True);limit=time.monotonic()+60","""if cmd.split()[0] in ('replace','undo'):
                tmp=root/'pick.tmp';tmp.write_text(cmd);tmp.replace(root/'pick')
            else:print(cmd,flush=True)
            limit=time.monotonic()+60""")
        if commands[-1]=='end':
            text=text.replace('            if not c:continue',"""            if p=='GAME_OVER' and len(rows)==len(cfg['commands']):
                rows.append(dict(page=p,hp=g['current_hp'],maximum=g['max_hp'],gold=g['gold'],screen_state=g['screen_state'],rights=rights))
                return finish('settled')
            if not c:continue""")
        with TemporaryDirectory() as tmp:
            peer=Path(tmp)/'peer.py';peer.write_text(text)
            result=baseline.live.run(seed,'roster-'+label,sources,peer,prepare)
            result.update(peer_sha256=campaign.sha(peer))
        return result
    def configuration(book):
        cfg=baseline.configuration(book)
        return dict(cfg,commands=['end',*commands])
    target=HERE/('RETAIL_'+label+'.json')
    def write(_path,out):
        campaign.write(target,out)
    source=SimpleNamespace(**dict(vars(baseline.shapes.source),campaign=SimpleNamespace(read=campaign.read,sha=campaign.sha,write=write)))
    shapes=SimpleNamespace(**dict(vars(baseline.shapes),source=source))
    execute=bind(baseline.main,configuration=configuration,live=SimpleNamespace(run=local_run),shapes=shapes)
    try:execute()
    except KeyError:
        if not target.exists():raise
    out=campaign.read(target)
    assert out['status']=='settled' and out['inputs']['commands']==['end',*commands]
    print(label,len(out['rows']),out['rows'][-1]['page'],flush=True)
if __name__=='__main__':
    cli=ArgumentParser();cli.add_argument('label');cli.add_argument('commands',nargs='+')
    a=cli.parse_args();run(a.label,a.commands)
