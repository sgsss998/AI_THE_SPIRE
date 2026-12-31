"""Drive the real Cleric route and send the preview cancellation through the production collector."""
import builtins
import json
from pathlib import Path
import sys

import route
import fresh_peer


def main(root):
    config = json.loads((root / 'transport.json').read_bytes())
    native = fresh_peer.native_tools(config)
    forced = (*native[:5], lambda *args: (173, 'exercise the native purge preview'))
    original_snapshot = route.snapshot
    observed = None
    pending = None
    boundaries = 0

    def inspect(packet):
        nonlocal observed, pending, boundaries
        boundaries += 1
        observed = dict(raw=packet, session='original-cleric', sequence=boundaries, decision_hash=native[2](packet))
        summary = original_snapshot(packet)
        if pending:
            receipt = fresh_peer.purge_cancel_receipt(pending, observed)
            if receipt:
                summary['adapter_receipt'] = receipt
                summary['adapter_input'] = pending
                summary['adapter_result'] = observed
                pending = None
        return summary

    def submit(command, **options):
        nonlocal pending
        if command == 'key CANCEL':
            aid, command, hand, _, legal, _ = fresh_peer.select_action(observed, None, forced)
            if aid != 173 or aid not in legal or command != 'key CANCEL' or hand is not None:
                raise ValueError('The original card preview did not bind to the policy action')
            pending = observed
        builtins.print(command, **options)

    route.snapshot = inspect
    route.print = submit
    route.run(root)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
