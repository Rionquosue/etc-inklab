"""Coordinate search over the brush settings: each round tries every setting a step up and down
(one harness run), keeps the best, and halves the steps when nothing improves."""
import sys, json, subprocess, copy, os
S = sys.argv[1]; M = S + '/match'; rounds = int(sys.argv[2])
tg = json.load(open(M + '/target.json'))
col = '#%02x%02x%02x' % tuple(int(round(v)) for v in tg['ink'])
state_file = M + '/tune_state.json'
if os.path.exists(state_file):
    st = json.load(open(state_file))
else:
    st = {'best': {'brush': {"hardness": 80, "spacing": 4, "flow": 100, "opacity": 100, "pressureSize": True, "speedSize": 0, "speedFlow": 0,
                              "taperIn": 0, "taperOut": 0, "streamline": 0, "pressureFlow": 0, "pressureOpacity": 0, "tip": "bristle",
                              "tipAngleFrom": "direction", "tipAngle": 0, "tipRoundness": 70, "grain": "paper", "grainScale": 100,
                              "grainStrength": 70, "dryness": 0, "wetEdges": 0, "color": col},
                    'sizeScale': 1.1, 'pressureGamma': 1.0},
          'steps': {"sizeScale": 0.1, "pressureGamma": 0.2, "speedSize": 10, "speedFlow": 10, "taperIn": 30, "taperOut": 30, "streamline": 10,
                    "pressureOpacity": 10, "pressureFlow": 10, "tipRoundness": 10, "grainScale": 30, "grainStrength": 10, "flow": 10, "wetEdges": 10, "spacing": 2},
          'score': None, 'history': []}
lims = {"sizeScale": (0.5, 2.0), "pressureGamma": (0.3, 3.0), "speedSize": (0, 100), "speedFlow": (0, 100), "taperIn": (0, 2000), "taperOut": (0, 2000),
        "streamline": (0, 95), "pressureOpacity": (0, 100), "pressureFlow": (0, 100), "tipRoundness": (5, 100), "grainScale": (10, 1000),
        "grainStrength": (0, 100), "flow": (1, 100), "wetEdges": (0, 100), "spacing": (1, 50)}
def score(r):
    return r['iou'] - 1.5 * abs(r['lum_mean'] - tg['lum_mean']) - 1.5 * abs(r['lum_std'] - tg['lum_std'])
def get(c, k): return c[k] if k in ('sizeScale', 'pressureGamma') else c['brush'][k]
def put(c, k, v):
    c = copy.deepcopy(c)
    if k in ('sizeScale', 'pressureGamma'): c[k] = v
    else: c['brush'][k] = v
    return c
def run(cfgs):
    json.dump(cfgs, open(M + '/configs.json', 'w'))
    subprocess.run([M + '/run.sh'], env=dict(os.environ, MATCH_DIR=M), check=True, stdout=subprocess.DEVNULL)
    return json.load(open(M + '/results.json'))
for rnd in range(rounds):
    best = st['best']
    cands = [('base', None, best)]
    for k, step in st['steps'].items():
        lo, hi = lims[k]
        v = get(best, k)
        for nv in (v - step, v + step):
            nv = max(lo, min(hi, round(nv, 4)))
            if nv != v: cands.append((k, nv, put(best, k, nv)))
    # The tip itself, once in a while.
    alt = put(best, 'tip', 'round' if best['brush']['tip'] == 'bristle' else 'bristle'); cands.append(('tip', alt['brush']['tip'], alt))
    res = run([c for _, _, c in cands])
    scored = sorted(((score(r), i) for i, r in enumerate(res)), reverse=True)
    base = score(res[0])
    top, ti = scored[0]
    k, nv, c = cands[ti]
    line = f"round {len(st['history'])+1}: base {base:.4f} best {top:.4f} via {k}={nv} iou {res[ti]['iou']:.3f} mean {res[ti]['lum_mean']:.3f} std {res[ti]['lum_std']:.3f}"
    print(line, flush=True)
    st['history'].append(line)
    if top > base + 1e-4:
        st['best'] = c; st['score'] = top
    else:
        st['steps'] = {kk: vv / 2 for kk, vv in st['steps'].items()}
        st['score'] = base
    json.dump(st, open(state_file, 'w'), indent=1)
print('best', json.dumps(st['best']), 'score', st['score'])
