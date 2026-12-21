# Local InkLab tuning

## What counts as a pass

All six unrounded scores must reach 0.90 in the same full replay, then do so again on a fresh run. The four existing metrics in scripts/score.py are silhouette intersection over union, tone histogram overlap, signed-distance edge profile agreement and onset-delay CDF agreement. The composite average never triggers success. The two additional scores use time-resolved video observations.

The tracker uses 540 × 726 frames at 30 Hz, registered to the 2000 × 2000 replay using target.json. The start frame comes from start.npy. Every 100 ms, measure patches of 6 × 6 tracker pixels. Use pairs 100 ms apart after the nearest pen pass, excluding new contact, the reference artwork and likely obstructions. Require at least 18 usable pixels in each patch. Only pairs near sampled pen times are retained. A 3 × 3 average on the simulation grid approximates a tracker pixel.

Estimate visible ink opacity from luminance relative to the paper and the dark ink calibration. Pixels lacking green evidence count as clear only if paper-like. On the replay side use the developing optical depth before the final bake.

1. **Front motion** compares the signed change in occupied area above 0.22 opacity. Ignore changes below 0.06 of the patch.
2. **Pigment motion** compares the signed change in mean optical density, computed as −log(max(0.08, 1 − opacity)). Ignore changes below 0.06 density units. Adjacent fading and darkening patches register as losses and gains. This measures visible redistribution. It cannot identify individual particles, distinguish binding from evaporation, or directly measure liquid velocity.

For either change vector compare the same places and times using

    agreement = 1 − sum(abs(reference − replay)) / sum(abs(reference) + abs(replay))

Exact moving matches score one. Reversed motion or a frozen simulation against a moving target scores zero. Jointly static patches add no credit. Missing reference motion fails the check. Registration error, compression, pen occlusion and inaccurate inferred pressure can prevent a pass. Repeating the same clip checks reproducibility only. The settings have no demonstrated generalization to other papers or gestures.

## Training and recovery

The [extreme learning machine method](https://doi.org/10.1016/j.neucom.2005.12.126) uses a fixed random hidden layer and a trained output layer. Here 16 normalized inputs feed 48 tanh units. The six outputs use ridge regression on those activations and the inputs. Refit after each measured replay. Proposals combine mutations of eight leaders with whole-domain exploration. Rank by worst remaining deficit plus mean squared deficit, with a prediction uncertainty bonus for exploration. Every eleventh proposal explores independently. Only measured results enter the checkpoint. No external services or language models run in the loop.

Run `bash brush-study/tuner/start.sh /absolute/path/to/new/run` from InkLab with the sibling ETC checkout and lab virtual environment. The parent needs room for the xpost link to the video. Use a fresh directory after changing video, scoring or solver code. One worker owns each run. It retains up to 512 observations, a small network.npz, best settings and the current render. State files are replaced atomically. A PAUSE file stops the loop after its current trial. Remove PAUSE to resume. The installed VM service is inklab-tune.service. Use `systemctl --user stop inklab-tune.service` or `systemctl --user start inklab-tune.service`. Disable with `systemctl --user disable --now inklab-tune.service`.

Read status.json for progress. READY.json and a desktop notification signal two passing renders. The script exits at that point. Keep the candidate for human review before changing application defaults. A pass is not guaranteed.

## Parallel training and watchdog

The VM service uses seven independent replay slots on CPUs 0–6, reserving CPU 7 for other work. Each slot uses a single-threaded numerical library. Two slots at a time may run the memory-intensive scorer. One coordinator updates the model, best result and checkpoint as replays complete. Direct script runs default to one slot unless INKLAB_WORKERS is set (maximum seven).

The local inklab-watch.timer runs on ten-minute clock boundaries. Its first check records watch.json. If best loss improves by less than 0.001 over 50 trials it mixes leaders from individual scores with more global search. At 100 such trials it also refreshes the hidden features and fits the retained measurements again. The next check returns to ordinary search when improvement resumes. Neither recovery changes the measurements or pass thresholds.

The watchdog restarts a failed service or an active service with no checkpoint update for ten minutes, with a twenty-minute cooldown. It respects a manual stop, PAUSE and READY.json. To disable monitoring use `systemctl --user disable --now inklab-watch.timer`. To stop training as well use `systemctl --user stop inklab-tune.service`.
