"""Run the original seven- and nine-body controls without changing their historical results."""
from pathlib import Path
from unittest.mock import patch
import json

from ...deep_state.reptomancer_limit import probe as nine
from ...deep_state.reptomancer_seven import verify as seven
from ... import campaign

HERE = Path(__file__).resolve().parent

def main():
    checks = {}
    for module in (seven,nine):
        def compare(path, result):
            stored = json.loads(path.read_bytes())
            assert stored == json.loads(json.dumps(result)), path
            checks[module.__name__] = {'record': str(path.relative_to(HERE.parents[1])),
                                       'sha256': campaign.sha(path), 'matched': True}
        with patch.object(module,'write',compare):
            module.run()
    assert len(checks) == 2
    campaign.write(HERE / 'HISTORICAL.json', checks)
    print(checks, flush=True)

if __name__=='__main__':
    main()
