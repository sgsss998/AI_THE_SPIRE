"""Replay both original HP controls through the corrected public session."""
from ..registered_reward_and_selection import edition as parent
from . import candidate, model

if __name__ == '__main__':
    edition = candidate.wrap(parent)
    data = model.branches(edition)
    model.campaign.files.write(model.HERE/'CORRECTED.json',data)
    for row in data['branches']:
        print(row['delta'],row['after'],row['final_monster'][:10],flush=True)
