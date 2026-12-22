# Claude turnover — InkLab and ETC

## Read before starting anything

The user stopped training for brush development. Leave workers stopped until explicitly asked. Keep work scoped to InkLab and the shared Rust simulation. Do not run Gradle, build the ETC UI or launch a second worker pool. The VM froze during an earlier build. Keep chat updates short and do routine search locally.

The shared source is in the sibling ExTemporeCreare repository on inkflow at 36c4c20530987854d3fe6255cd8636cc4e741f98, under engine/crates/ink-sim. InkLab on main uses that crate via lab/Cargo.toml. The previous [study and images](brush-study/tuner/gesture-absorption/README.md) describe the precommit worktree. Its old Git hashes are historical. The experimental absorption.patch is deliberately separate from the live solver.

## VM snapshot at turnover

Checked 2026-12-22 around 09:33 EST. Recheck before acting. These are systemd **user** units under ~/.config/systemd/user, outside Git.

| Unit | Observed state | Purpose |
|---|---|---|
| inklab-tune.service | inactive, enabled | start.sh builds the offline Rust CLI and runs train.py |
| inklab-watch.timer | inactive, enabled | calls inklab-watch.service every 10 minutes |
| inklab-watch.service | inactive | one-shot watch.py, not a permanent process |
| inklab-export.timer | active, enabled | separate one-shot JPEG export every 15 minutes |

Inactive and enabled means the next user-manager startup can restart training. No PAUSE or READY.json was present. No unit settings were changed during turnover.

Local paths for the commands below:

```bash
L="$HOME/Documents/etc-inklab"
E="$HOME/Documents/ExTemporeCreare"
W="$HOME/Documents/Codex/2026-12-20/lo/work"
F="$W/shared/fit"
T="$L/brush-study/tuner"
P="$L/.venv/bin/python"
```

The live checkpoint is outside the repositories. At inspection state.json contained **9,126 completed evaluations, 512 retained rows, accepted trial 6823 with 64 hairs**. Version guarded-appearance-1, blend parent 4146, tone target 0.853297. The saved best.txt is byte-identical to [this preset](brush-study/tuner/gesture-absorption/best.txt). Trial numbers are evaluations, not training epochs. The accepted image and scores are from the older model. They do not demonstrate the performance of the new volumetric solver. The current solver with exactly those inputs is the flickrate replay in the study. Do not promote a higher arithmetic mean without checking the guard.

## Read-only check-in

```bash
systemctl --user show inklab-tune.service inklab-watch.timer inklab-export.timer -p Id -p ActiveState -p UnitFileState
systemctl --user list-timers --all 'inklab*'
journalctl --user -u inklab-tune.service -u inklab-watch.service -u inklab-export.service -n 20 --no-pager
"$P" - "$F/status.json" <<'PY'
import json,sys
s=json.load(open(sys.argv[1]))
b=s['best']
print(s['completed'],b['trial'],b['settings'][29],b['scores'],b['detail'],b.get('pool_error'),s.get('blocked'))
PY
ls -lt "$HOME/pictures/inklab_output" | head -4
df -h "$F"
```

The export service runs $W/shared/export_inklab.py. It checks status.json and best.json for a consistent accepted trial and combines target_rgb.png on the left with best.ppm on the right. Filenames use local YYYY-MM-DD_HH-MM-SS_TRIAL.jpeg in lowercase ~/pictures/inklab_output. Latest verified was 2026-12-22_09-30-00_6823.jpeg. A new timestamp with the same ID is expected whenever the incumbent stays put, including when tuning is stopped. The watcher does not export images.

## Worker mechanics

- [start.sh](brush-study/tuner/start.sh) builds lab with Cargo offline and locked into $F/build. It expects prepared motion.npz and replay assets. It can bootstrap missing assets, so confirm the path before starting. BLAS, OMP and MKL are each limited to one thread. The service sets seven workers, CPU affinity 0–6, CPUQuota 700%, Nice 12, MemoryHigh 3500M, MemoryMax 4G. Leave CPU 7 free. Avoid concurrent builds.
- [train.py](brush-study/tuner/train.py) holds a manager lock, feeds slot-0 through slot-6 and atomically replaces state/status snapshots. PAUSE stops new submissions while running work drains. READY.json prevents a fresh run. Check both before troubleshooting. Do not remove either blindly.
- [surrogate.py](brush-study/tuner/surrogate.py) fits a small local radial-basis model with pairwise interactions. [blend.py](brush-study/tuner/blend.py) tries near-win mutations, then crossover, then proposals. Nonwinning rows can pass good characteristics to offspring. The [bristle bounds](brush-study/tuner/bristles.json) cover 20 controls. Count is zero-based index 29 of 49, any integer 1–512. A recurring 64 in exports only identifies the accepted winner.
- Acceptance requires tone, IoU, sharpness and grain at least as good as the incumbent, width and pooling error no worse, and lower ranked loss. Edge and diffusion timing are reported separately. front_motion and pigment_motion remain unvalidated and BLOCKED in guard.py. READY requires an empty block list and all required scores at least 90% twice. Never claim 90% completion from timing or the aggregate alone.
- [watch.py](brush-study/tuner/watch.py) ignores PAUSE and READY runs. A failed service or an active checkpoint stale for 600 seconds can trigger restart, with 1,200 seconds cooldown. An inactive service stays idle. Weak accepted-loss improvement over 50/100 trials triggers diversification/reseeding when prior rows are available. watch.json records the decision.

## Before an authorized restart

1. Recheck the user units and checkpoint. Keep tune and watch stopped during migration. Preserve a dated snapshot of state.json, status.json, best.json, best.txt, best.ppm, floor.ppm, blend-seed.json, network.npz, watch.json, challenger files and trial.log. Keep the original assets and archives. Never mix evaluations from different solvers.
2. In an isolated copy, replay the same 49 values on the installed shared solver with the original paper, probes and path. The local study directory $W/tuft-study/fray/core currently contains the experimental absorption change. Do not use that build for the live baseline. The local flickrate.ppm and flickrate.bin are comparison artifacts. Verify source and preset identity before reusing any result.
3. Recompute scores, detail, pooling error, diagnostic values and blend loss. Carry the evaluation counter forward. Initialize the incumbent and blend floor from the measured replay, reset the retained rows, parents, seed, anchors, watcher epoch and model cache consistently. Re-evaluate promising older donors before using them. Ensure best/floor images and state/status/best IDs agree. There is no automatic solver-version migration in start.sh. Coordinate with the exporter so it never labels an old image with the new ID.
4. Only after user authorization and a consistent baseline, start the manager and timer with `systemctl --user start inklab-tune.service inklab-watch.timer`. Verify fresh state updates, CPU affinity, memory and a new comparison. To stop, use `systemctl --user stop inklab-watch.timer inklab-watch.service inklab-tune.service`. Export is independent.

## Research priorities

The goal is expressive calligraphic frays with sharp wet edges and convincing ink movement. Preserve genuine gaps. Pale interior paper noise and physical wicking are different issues. The latest black 永 sample had pigment in all 702 pale interior pixels. The experimental correction reduced that to five but worsened green replay tone and grain. Next isolate optical fill from bracketed capillary transport. Compare both speeds and the registered reference before promoting a change. The installed brush passed 22 isolated simulation tests before the paper experiment. No UI verification was requested. See [the handoff](brush-study/tuner/gesture-absorption/README.md) for measurements, limitations, scripts and reproduction.
