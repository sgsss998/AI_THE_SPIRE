from pathlib import Path
from .paired import HERE,campaign

def run():
    root=HERE.parents[3]
    names=('session.py terminal.py surrounded.cpp profile.cpp profile.py retail_profile.py edition.py fixed.py entry.cpp paired.py '
           'NativeFourth.java ClockRead.java peer.py original.py forward.py RULES.json rules.py adjudicate.py loot.py complete.py compatibility.py '
           'PARENT.json EXACT.json PROFILE.json VERIFIED.json FORWARD.json VICTORY_PAIR.json HEART_VICTORY.json ELITE_REWARD.json COMPATIBLE.json '
           'test_fourth.py REPORT.md publish.py').split()
    names.extend(p.name for p in sorted(HERE.glob('*-retail.json.gz')))
    files={str((HERE/n).relative_to(root)):campaign.sha(HERE/n) for n in names}
    props=campaign.read(HERE/'COMPATIBLE.json')
    campaign.write(HERE/'PUBLISH_FOURTH.json',dict(entry='experiments.sa_calibration_round7.development_pairs.act_four_edits.retail_profile.wrap(parent)',**props,original_comparison_frames=100,original_conditional_heart_win=True,ordinary_fourth_act_entry=False,files=files))
if __name__=='__main__':run()
