from . import negative, paired, verify

def test_original_and_registered_routes():
    verify.run()

def test_all_original_menu_choices():
    for index, branches in verify.BRANCHES.items():
        for branch in branches:
            paired.run(index, branch)

def test_wrong_encounter_and_bottle():
    negative.run()
