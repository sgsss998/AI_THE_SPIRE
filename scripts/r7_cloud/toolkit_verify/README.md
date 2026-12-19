The four verification Python files and the accompanying MIT license are unmodified from
bpblakely/sts-lightspeed-toolkit at f46fed59175646254b284c27e677a9b32ca5b748.
The independent runner imports verify.lightspeed_adapter for its canonical
monster identifiers. Its import closure is verify.replay and verify.trace_cache,
plus Python's standard library. The staging probe places the originals under
vendor/sts-lightspeed-toolkit/verify and the license in the parent.

The additional unmodified bindings/sts_rl/rewards.py, from the same upstream commit,
computes observation-delta rewards for the 837-action training wrapper. It uses NumPy.
The probe puts it back at its upstream path and checks any existing copy for a byte conflict.
SHA-256: 102aba50a04fc4bdeb1601f98749cd5c5f706bb405c2fd9c4710c55a64595165.
