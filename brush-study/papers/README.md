# Xuan paper study

Three deterministic 2,000 × 2,000 tiles with a matching 16-bit height field. All texture is generated from noise and simulated strands. Source images are linked for inspection. They are not included or needed at runtime.

Use Python 3 with NumPy, SciPy and Pillow. From the folder containing generate.py, run:

    python3 generate.py soft my-paper
    python3 measure.py my-paper/rice-paper.png

Choose soft, xuan, yunlong, cotton, fine or felt, and optionally append --seed 4120. Use a fresh destination. The source download includes paper.py one directory above generate.py. The paper image is RGB, and the grayscale height is intended for transport in linear space.

In the InkLab checkout, run from brush-study:

    out=$(mktemp -d)
    bash setup.sh "$out" soft
    bash sweep.sh "$out" results/best.txt

Without a second argument, setup.sh preserves the original Bark paper for reproducible comparisons. The app itself is unchanged.

## Measurements

See paper-references.html and references.json for all 15 measured regions. For each, compare the mean RGB level after lighting removal. Fine, mid and large energy are standard deviations of successive Gaussian band differences at 0, 1, 4 and 10 pixels. measure.py also reports spatial correlation, dark and light tails and directional strength. Its normalized distances are descriptive. They are not percentages of realism. The photographs do not give a common physical scale. The mean values differ with crop scale, exposure, camera processing and screen lines. Palette choices are visual.

The first search sampled 430 combinations per family, fitting median features on eight fine and four coarse photos. Three additional photos were first-pass checks. The softer preset and the less regular Yunlong screen were subsequently adjusted after viewing those results. Final agreement is therefore in-sample. Local contrast for the old tile was 2.64. Soft Xuan is 3.02, Fine Xuan 4.86 and Yunlong 12.27.

The reflected paper pattern is distinct from the microscopic height used for wicking. The final height uses 80% of the original Bark height and 20% of the new height, rescaled to a standard deviation of 0.133. This preserves the existing small-scale wetting response. In video-scores.json the coupled entries use this mix. The other three named papers use their own unblended relief. The original is ../clean. All use the original Bark brush and the same guided pressure and tilt. Full-score changes of less than a point on one clip are weak evidence, especially given the uncertainty in its reconstructed pen path.

## Western cold press

See cold-press.html and cold-press-references.json for 15 additional crops. Each group uses four training crops and one check. The generator mixes sloping periodic impressions with locally perturbed spacing, rounded pulp, recessed pits and shading. The relief uses the pulp and pit fields directly. Surfaces describe appearance and do not certify physical composition or absorbency. The video is a separate stroke comparison using the same input as the Xuan tests.
