# Testing

```bash
python3 tests/test_art.py
```
```bash
xvfb-run -a python3 tests/test_matches.py
```
```bash
xvfb-run -a python3 tests/test_moves.py
```
```bash
xvfb-run -a python3 tests/test_input.py
```

| Test | Covers |
|---|---|
| `test_art` | Exactly seven arms in every pose of Min-Hapi and AION-NULL; palette limits |
| `test_matches` | 16 CPU-versus-CPU bouts using all 23 fighters and 16 arenas; fails on crash, error, hang or no damage |
| `test_moves` | 13 forced moves per fighter (normals, throw, specials, one Severance), 299 checks |
| `test_input` | Typed key presses trigger a special and both Severances (one fighter) |

## Checked by hand under a virtual display (version 0.1.0)
Title, intro, character and arena select, encyclopedia, archives, local two-player on one keyboard,
online host/join between two copies on one machine, and that Story, Boss Challenge and Tournament reach a fight.

## Not yet tested
- The Windows executable (it compiles; it has never been run).
- Real Linux Mint hardware, GPUs, gamepads, fullscreen.
- Online play across a network, with latency.
- Sound by ear: tests run with a silent audio device.
- Finishing a story campaign, arcade ladder, tournament or boss run, and the unlocks they grant.
- Survival, Training, Custom Match, CPU Versus CPU menu entries, Options screens.
- Game balance.
