"""Hold the CommunicationMod purchase until the real policy entry supplies it."""

source = '''
from time import monotonic, sleep

original_choose = choose

def choose(snapshot, previous, tools):
    if pending_buy or i >= len(steps) or steps[i]["type"] != "purchase":
        return original_choose(snapshot, previous, tools)
    request = folder / "SHOP_REQUEST.json"
    temporary = request.with_suffix(".partial")
    temporary.write_text(json.dumps(snapshot))
    temporary.replace(request)
    response = folder / "SHOP_RESPONSE.json"
    deadline = monotonic() + 90
    while not response.exists():
        if monotonic() > deadline:
            fail("No verified policy command for the purchase")
        sleep(.05)
    choice = json.loads(response.read_text())
    if any(choice["frame"][k] != snapshot[k] for k in ("session", "sequence", "raw_hash")):
        fail("Policy command is for a different original frame")
    result = original_choose(snapshot, previous, tools)
    if result[1] != choice["target"]["command"]:
        fail("Policy target conflicts with the independently bound original purchase")
    aid, _, key, act, legal, _ = result
    return aid, choice["target"]["command"], key, act, legal, "verified policy shelf object"
'''
