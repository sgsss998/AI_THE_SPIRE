"""Run all registered negative checks and original branches published by the serial retail fixtures."""
from . import source,controls,paired,edition
from time import sleep,monotonic
def run():
    sig=edition.interface_signature().state_sha256;folder=source.HERE/'replays'/sig;folder.mkdir(parents=True,exist_ok=True)
    controls.run()
    for c in source.cases():
        case=source.files.read(source.HERE/f"CASE_{c['index']}.json")
        for mode in ('keep','drop') if any(case['before']['belt']) else ('keep',):
            path=source.HERE/f"ORIGINAL_{case['index']}_{mode}.json";start=monotonic()
            while not path.is_file() and monotonic()-start<800:sleep(5)
            paired.run(path)
if __name__=='__main__':run()
