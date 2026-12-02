"""Compare stored ordered action packets using the same on-disk JSON representation."""
import hashlib
import json
from pathlib import Path

def checked(root):
    def read(path):
        return json.loads(path.read_bytes())
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    rows=[]
    for case in sorted(root.glob('CASE_*.json')):
        item=read(case)
        for other in item['older']:
            path=root.parent/'registered_following_reward_origins'/other['file']
            assert sha(path)==other['sha']
            archived=read(path)
            same=item['undecided']==archived['undecided']
            assert same == (item['index']!=4925)
            rows.append(dict(index=item['index'],ordered_choices_match=same,actions_match=item['route_actions']==archived['route_actions'],
                             case_sha256=sha(case),prior_sha256=sha(path),action_rights=len(item['undecided'])))
    assert len(rows)==8 and sum(r['actions_match'] and r['ordered_choices_match'] for r in rows)==7
    return rows

if __name__=='__main__':
    print(json.dumps(checked(Path(__file__).resolve().parent),indent=2))
