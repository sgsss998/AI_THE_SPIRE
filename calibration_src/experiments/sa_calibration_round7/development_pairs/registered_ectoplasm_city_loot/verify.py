import argparse
import json
from pathlib import Path
from ..registered_ectoplasm_next_fight.verify import verify_reward

def verify(root):
    result = verify_reward(root, enemy='Shelled Parasite', before_steps=345, gold=20,
                           health=28, next_steps=383, next_floor=22)
    assert result['natural']['end'] == 'unsupported'
    assert result['natural']['gaps'] == ['reward_page_semantics_unverified']
    return result

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--evidence', type=Path, default=Path(__file__).resolve().parent)
    print(json.dumps(verify(cli.parse_args().evidence), indent=2))
