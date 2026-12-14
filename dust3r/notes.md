Notes for DUSt3R (Wang, Leroy, Cabon, Chidlovskii, Revaud; CVPR 2024). Page numbers follow the arXiv v3 PDF.
Format is described at the top of lib.js; run `node tools/check.mjs dust3r` after editing.

## The classical pipeline, and why it breaks
page: 2
quote: an MVS algorithm is only as good as the quality of the input images and camera parameters
tag: Context
topic: Background

Reconstructing a scene from photos has traditionally been a chain of separate steps: match keypoints, solve for cameras with Structure-from-Motion and bundle adjustment, then triangulate every pixel with Multi-View Stereo ([the terms](#five-terms-from-classical-3d-reconstruction)).

Each step takes the previous one's output as truth. If SfM fails (few views, shiny surfaces, little camera motion, as the introduction lists), nothing downstream works. That is the sentence quoted here.

## One network, two photos, no cameras
page: 2
quote: a network that can regress a dense and accurate scene representation solely from a pair of images
tag: Core idea
topic: Background

DUSt3R replaces the chain with one network that takes **two images and nothing else**, not even intrinsics, and outputs dense 3D for both. Cameras, depth and matches are read off that output afterwards.

"Inconvenient photos" is the use case: a few snapshots from unknown phones, at angles SfM would not accept.

## Five terms from classical 3D reconstruction
page: 3
quote: at reconstructing sparse 3D maps while jointly determining camera parameters from a set of images
tag: Context
topic: Background

- **Intrinsics**: a camera's internal geometry. Mainly the **focal length** (how strongly it magnifies) and the **principal point** (where the optical axis hits the image). They turn a pixel into a ray direction.
- **Extrinsics** or **pose**: where the camera was and which way it pointed, a rotation and a translation.
- **Structure-from-Motion (SfM)**: match keypoints across images, then solve for poses (and often intrinsics) plus a sparse 3D point cloud. COLMAP is the standard tool.
- **Bundle adjustment (BA)**: SfM's final step. It moves cameras and points together to minimize **reprojection error**, the pixel distance between where each 3D point projects and where it was detected.
- **Multi-View Stereo (MVS)**: with cameras known, triangulate every pixel to get dense geometry.

## A pointmap: one 3D point per pixel
page: 3
quote: we denote a dense 2D field of 3D points as a pointmap
tag: Core idea
topic: Representation

A **pointmap** $X \in \mathbb{R}^{W \times H \times 3}$ is an image whose "colour" at each pixel is the $(x, y, z)$ position of the surface that pixel sees. It is pixel-aligned like a depth map, but it is a point cloud as well.

Compare it with a depth map $D$. To turn depth into 3D you need the intrinsics $K$ (Eq. 1, page 4):

$$
X_{i,j} = K^{-1} \begin{bmatrix} i\, D_{i,j} & j\, D_{i,j} & D_{i,j} \end{bmatrix}^\top
$$

A pointmap has $K$ folded in already. Predicting it means the network never has to be told the focal length; the pointmap's shape encodes it, and it can be [solved for afterwards](#reading-off-matches-focal-length-and-pose). Depth itself is just the third channel, $D = X_{:,:,2}$.

## One surface per pixel, and a still scene
page: 3
quote: We assume here that each camera ray hits a single 3D point
tag: Caveat
topic: Representation

A pointmap stores one 3D point per pixel, so two assumptions come with it, stated on this page: every pixel sees exactly **one** surface point (no glass, no smoke), and the scene is the same in both photos.

## Both pointmaps in camera 1's frame
page: 4
quote: both pointmaps are expressed in the same coordinate frame of I1
tag: Core idea
topic: Representation

The network outputs two pointmaps, one per image, and **both use the first camera's coordinates**: $X^{1,1}$ for image 1 and $X^{2,1}$ for image 2, written in camera 1's frame. (Notation: $X^{n,m}$ is image $n$'s points in camera $m$'s frame.)

This is where the camera pose goes. Image 2's points come out already moved into camera 1's frame, so the relative pose is implicit in the output: run the pair the other way round, get $X^{2,2}$, and the rigid transform between $X^{2,2}$ and $X^{2,1}$ *is* the pose. Same scene, two point clouds, already aligned: matching is a nearest-neighbour search in 3D.

## The scale stays unknown
page: 4
quote: are regressed up to an unknown scale factor
tag: Caveat
topic: Representation

Two photos cannot tell a dollhouse from a house, so the pointmaps carry no absolute size. The loss is [scale-normalized](#a-plain-3d-loss-made-scale-free-plus-learned-confidence) for that reason, and every depth benchmark [rescales the predictions](#every-depth-number-is-median-scaled) before scoring.

## Two ViT branches that talk through cross-attention
page: 4
quote: each token of a view attends to all other tokens of the other view
tag: Method
topic: Architecture

The architecture (Fig. 2):

1. **Encoder, shared.** Each image is cut into patches and run through the same ViT-Large, separately. Weight sharing makes the two encodings comparable.
2. **Decoder, two branches.** Each branch is a ViT-Base whose blocks do self-attention within its own view, then **cross-attention** to the other view's tokens, then an MLP. Looking at the other image in every block is where correspondence and relative geometry get worked out.
3. **Heads.** Branch 1 predicts $X^{1,1}$ and a confidence map; branch 2 predicts $X^{2,1}$ and its confidence. Branch 2 must also apply the pose. The final model uses a DPT head, which upsamples tokens back to pixels.

The layout is CroCo's, deliberately ([next note](#croco-pretraining-mae-with-a-second-view)).

## No camera model inside the network
page: 4
quote: pointmaps do not necessarily correspond to any physically plausible camera model
tag: Method
topic: Architecture

What the architecture lacks matters as much as what it has: no epipolar geometry, no cost volume, no camera model. Nothing forces the outputs to be consistent with a pinhole camera.

Geometric consistency is learned instead, from training targets that have it. The paper's bet is that a generic transformer plus strong pretraining beats task-specific modules.

## CroCo pretraining: MAE with a second view
page: 4
quote: heavily benefit from CroCo pretraining
tag: Context
topic: Pretraining

**CroCo** (cross-view completion; Weinzaepfel et al., 2022, same group at Naver Labs) is the self-supervised pretraining DUSt3R starts from: [MAE](mae/), plus a twist.

- MAE hides most patches of one image and reconstructs them from the rest ([the encoder never sees a mask token](mae/#the-encoder-never-sees-a-mask-token)).
- CroCo hides most patches of image 1 and gives the decoder a **second, unmasked image of the same scene from another viewpoint**. Filling the gaps means finding what part of image 2 matches each missing patch, and how the new viewpoint warps it.

No labels, just overlapping photo pairs. It teaches correspondence and rough 3D, DUSt3R's job too; hence the identical architecture. DUSt3R swaps CroCo's pixel head for a pointmap head and fine-tunes on 3D targets. Its weights are CroCo v2 (Table 7, page 17).

## CroCo is worth about as much as 512 pixels
page: 9
quote: crucial role of pretraining and high resolution
tag: Result
topic: Pretraining

The ablations in Tables 1–3 (pages 8–9):

| | multi-view depth: avg rel ↓ / inliers ↑ | NYUv2 depth rel ↓ | Cambridge St Mary's (cm/°) |
|---|---:|---:|---:|
| 224 px, no CroCo | 9.37 / 40.4 | 14.51 | 46 / 1.51 |
| 224 px, CroCo init | 6.85 / 54.6 | 10.28 | 11 / 0.38 |
| 512 px, CroCo init (final) | 4.73 / 64.5 | 6.50 | 7 / 0.24 |

CroCo initialization is worth about as much as moving from 224 to 512 pixels. Two caveats: the "512" row also has the DPT head where the 224 models use a linear one (Table 7), so it bundles resolution and head; and the no-CroCo training schedule is not described separately.

## A plain 3D loss, made scale-free, plus learned confidence
page: 5
quote: To handle the scale ambiguity between prediction and ground-truth
tag: Math
topic: Loss

**Regression.** For each valid pixel $i$ of view $v$, the error is a 3D distance after normalizing each point cloud by its own scale:

$$
\ell_{\text{regr}}(v, i) = \left\lVert \frac{1}{z} X_i^{v,1} - \frac{1}{\bar z} \bar X_i^{v,1} \right\rVert, \qquad z = \frac{1}{|D_1| + |D_2|} \sum_{v} \sum_{i \in D_v} \lVert X_i^{v} \rVert
$$

$z$ is the mean distance of the predicted points from camera 1, $\bar z$ the same for the ground truth. Dividing each by its own scale means the network is never asked to guess absolute size.

The regression term is then weighted by a learned confidence ([next note](#confidence-learns-the-inverse-of-the-expected-error)).

## Confidence learns the inverse of the expected error
page: 5
quote: some parts in the image are typically harder to predict that others
tag: Math
topic: Loss

Some pixels cannot be predicted (sky, glass, regions only one image sees). The network outputs a confidence $C_i > 1$ per pixel and the loss becomes

$$
\mathcal{L}_{\text{conf}} = \sum_{v} \sum_{i \in D_v} C_i^{v,1}\, \ell_{\text{regr}}(v, i) - \alpha \log C_i^{v,1}
$$

For a pixel with expected error $\ell$, the loss in $C$ is $C\ell - \alpha \log C$, minimized at $C = \alpha / \ell$. So the network learns **the inverse of its own expected error**, with no confidence labels. Where the error is large it pays little for it; the $\log$ term stops it from setting every $C$ low. $C = 1 + e^{\tilde C}$ keeps it above 1, which, as the paper puts it, forces the network to attempt even the hard regions.

## Confidence steers everything downstream
page: 5
quote: Training network F with this objective allows to estimate confidence scores without an explicit supervision
tag: Method
topic: Loss

The confidence maps are used everywhere after the network: weighting the [focal and pose solvers](#reading-off-matches-focal-length-and-pose), weighting the [global alignment](#many-images-align-pointmaps-in-3d-not-pixels-in-2d), and choosing which image pairs overlap.

## Reading off matches, focal length and pose
page: 5
quote: can be trivially achieved by nearest neighbor (NN) search in the 3D pointmap space
tag: Method
topic: Downstream

Everything classical pipelines produce can be extracted from the two pointmaps.

**Matches.** Pixel $i$ in image 1 and pixel $j$ in image 2 correspond if their 3D points are each other's nearest neighbours (mutual NN).

**Focal length.** $X^{1,1}$ is in camera 1's own frame, so a pinhole camera should map each 3D point back to its pixel. Assuming a centred principal point and square pixels, with $(i', j')$ pixel coordinates relative to the image centre:

$$
f_1^* = \arg\min_{f_1} \sum_{i,j} C_{i,j}^{1,1} \left\lVert (i', j') - f_1 \frac{(X_{i,j,0}^{1,1},\, X_{i,j,1}^{1,1})}{X_{i,j,2}^{1,1}} \right\rVert
$$

A one-parameter robust fit, solved in a few iterations.

## Relative pose, three ways
page: 5
quote: Procrustes alignment is, unfortunately, sensitive to noise and outliers
tag: Method
topic: Downstream

DUSt3R outputs no cameras, yet the relative pose is a short computation away:

- **Classically**, from [matches plus focal length](#reading-off-matches-focal-length-and-pose).
- By **Procrustes**: the closed-form best rotation, translation and scale aligning $X^{1,1}$ with $X^{1,2}$. Sensitive to outliers.
- Robustly by **PnP-RANSAC**. PnP (perspective-n-point) solves a camera pose from known 3D points and their pixels; RANSAC repeats it on random subsets and keeps the answer most points agree with.

## Many images: align pointmaps in 3D, not pixels in 2D
page: 6
quote: To avoid the trivial optimum where
tag: Method
topic: Global alignment

The network sees two images at a time; for $N$ images:

1. **Pair graph.** Keep the pairs that overlap, found by image retrieval or by running every pair and keeping the confident ones.
2. **Predict** pointmaps for every kept pair $e = (n, m)$, both in camera $n$'s frame.
3. **Align.** Each pair is correct up to its own rigid motion and scale. Solve for one world pointmap $\chi^n$ per image, plus a pose $P_e$ and scale $\sigma_e$ per pair, so that every pair, moved into the world, agrees with them:

$$
\chi^* = \arg\min_{\chi, P, \sigma} \sum_{e \in E} \sum_{v \in e} \sum_{i=1}^{HW} C_i^{v,e} \left\lVert \chi_i^v - \sigma_e P_e X_i^{v,e} \right\rVert, \qquad \prod_e \sigma_e = 1
$$

The product constraint rules out shrinking everything to zero.

## Faster than bundle adjustment, but all pairs cost N squared
page: 6
quote: contrary to traditional bundle adjustment, this global optimization is fast and simple
tag: Method
topic: Global alignment

BA minimizes 2D reprojection error over sparse matched keypoints. DUSt3R's alignment minimizes 3D distance over every pixel, with no matching step, by plain gradient descent: a few hundred steps, seconds on a GPU.

The cost moves to inference: at about 40 ms per pair on an H100, running all pairs grows as $N^2$. The paper's multi-view experiments use 10 frames, 45 pairs.

## Cameras come out of the same optimization
page: 6
quote: Recovering camera parameters
tag: Method
topic: Global alignment

To get cameras, write each world pointmap through a pinhole model, $\chi^n = P_n^{-1} h(K_n^{-1}[iD;\, jD;\, D])$, and optimize the intrinsics $K_n$, pose $P_n$ and depth $D_n$ instead of free points.

Intrinsics are optimized per image, even for frames from one camera (appendix, page 14).

## Ground truth from three kinds of source
page: 2
quote: ground-truth annotations are either synthetically generated
tag: Method
topic: Data

Every training pair has ground-truth 3D; what varies is **where it comes from**. The paper's three-way split, with the eight datasets of Table 8 (page 17) sorted into it:

- **Rendered:** Habitat, Static Thing 3D, and BlendedMVS, which renders meshes that were themselves reconstructed.
- **Reconstructed by SfM:** MegaDepth (internet photos, SfM + MVS) and CO3Dv2 (object videos, COLMAP).
- **Captured with dedicated sensors:** ARKitScenes, ScanNet++, Waymo.

(Page 6 lists MegaDepth twice in its list of eight; Table 8 has it once.) Each epoch samples an equal number of pairs from every dataset, so small sets such as ScanNet++ (224k pairs, against ARKitScenes' 2,040k) are not drowned out.

## On SfM data, DUSt3R learns to copy COLMAP
page: 2
quote: reconstructed from SfM softwares
tag: Caveat
topic: Data

There is an irony worth noticing: for MegaDepth and CO3D the training targets are outputs of the SfM pipeline the paper argues against.

On those sources DUSt3R learns to reproduce COLMAP where COLMAP succeeded. The hope is that it generalizes to the cases where COLMAP fails.

## Supervised on 8.5M pairs; the self-supervision is upstream
page: 6
quote: we extract 8.5M pairs in total
tag: Method
topic: Data

"SSL across data sources" is a tempting description of DUSt3R. It is inaccurate. The paper says plainly that the model "is trained in a fully-supervised manner using a simple regression loss" (page 2), on [ground-truth 3D](#ground-truth-from-three-kinds-of-source).

Where self-supervision does enter:

- **Pretraining.** The starting weights come from [CroCo](#croco-pretraining-mae-with-a-second-view), trained on unlabeled image pairs.
- **Confidence** is learned [without labels](#confidence-learns-the-inverse-of-the-expected-error).
- **Pair mining** uses off-the-shelf retrieval and matching, the classical machinery.

## Pose: a large margin on CO3D, a smaller one on RealEstate10K
page: 7
quote: DUSt3R with global alignment achieves the best overall performance
tag: Result
topic: Evaluation

Multi-view relative pose with 10 random frames per sequence (Table 2, page 8). RRA@15 and RTA@15 are the share of image pairs whose relative rotation or translation direction is within 15°; mAA(30) averages accuracy over thresholds up to 30°.

On CO3Dv2, DUSt3R gets 96.2 RRA@15, against 80.5 for PoseDiffusion and 36.1 for COLMAP with SuperPoint/SuperGlue. The classical pipeline collapses on 10 frames spread around an object, which is the case DUSt3R was designed for. On RealEstate10K the mAA(30) lead is 67.7 against PoseDiffusion's 48.0, but [that comparison favours DUSt3R](#the-realestate10k-baseline-was-trained-on-co3d).

## CO3D is partly in-domain
page: 15
quote: we used 50 sequences for each category
tag: Caveat
topic: Evaluation

DUSt3R trained on 50 sequences per CO3D category, under 7% of CO3D's full training set. The test videos are new, but of the same kind, so the CO3D pose margin is not a zero-shot result.

## The RealEstate10K baseline was trained on CO3D
page: 7
quote: RealEstate10K results reported for PoseDiffusion are from the model trained on CO3Dv2
tag: Caveat
topic: Evaluation

The comparison is apples to oranges, in DUSt3R's favour. Trained on RealEstate10K, PoseDiffusion reaches about 80 mAA(30) (Table 5, page 15), above DUSt3R's 67.7.

The paper's argument is that DUSt3R never saw RealEstate10K either. That is fair for a zero-shot claim, but it is not a win over a specialist.

## Visual localization: competitive, with help
page: 7
quote: DUSt3R was never trained for visual localisation
tag: Result
topic: Evaluation

On 7Scenes and Cambridge (Table 1), DUSt3R is competitive with dedicated localizers, but it uses the query camera's known intrinsics and the database image's ground-truth 3D for scale.

Without the known focal length (Table 6, page 16), outdoor errors grow several-fold, which the appendix attributes to sparse ground truth on Cambridge.

## Depth: zero-shot, and close to supervised
page: 7
quote: It outperforms the self-supervised baselines
tag: Result
topic: Evaluation

**Monocular**, by feeding the same photo twice, $F(I, I)$; the two outputs coincide and depth is their third channel (Table 2). AbsRel is the mean of $|y - \hat y|/y$, lower is better.

DUSt3R clearly beats earlier zero-shot and self-supervised models: 6.50 on NYUv2 against 11.59 for SlowTv, the previous zero-shot best (SlowTv's better KITTI number does not count, since it trains on KITTI). It is within a point or so of the supervised ones: 10.74 on KITTI and 6.50 on NYUv2 against DPT-BEiT's 9.45 and 5.40, a model trained on each target. "On par" in the text is slightly generous; "close, without target-domain training" is accurate.

## Multi-view depth without any poses
page: 8
quote: achieves state-of-the-art accuracy on ETH-3D
tag: Result
topic: Evaluation

In Table 3 (page 9), DUSt3R uses no camera poses at all and still has the best average relative error (4.73) among learned methods, including those given ground-truth poses (Robust MVD, 6.3).

COLMAP, given intrinsics, is far better on DTU (0.7 vs 3.52) and has the higher inlier ratio on average (67.8 vs 64.5), at about 3 minutes per scene against 0.13 s.

## Every depth number is median-scaled
page: 8
quote: normalize predictions using the medians of the predicted depths
tag: Caveat
topic: Evaluation

DUSt3R's depth is defined only up to scale, so each prediction is rescaled to match the ground-truth median before scoring. That is the normal protocol for scale-free methods, but it means none of the depth numbers is a metric depth.

## Close is not precise: 1.7 mm on DTU against 0.3 mm
page: 9
quote: we reach an average accuracy of 2.7mm
tag: Caveat
topic: Limits

DTU is a lab benchmark of objects photographed with calibrated cameras. Table 4 reports the average distance between reconstruction and ground truth, in mm.

DUSt3R, given no cameras, reaches 2.68 mm accuracy and 1.74 mm overall. The best methods given the cameras reach 0.28–0.33 mm accuracy (Gipuma, handcrafted; GeoMVSNet, learned) and 0.30 mm overall (GeoMVSNet). That is about **8 to 10 times worse in accuracy** and about 6 times worse overall.

The paper's explanation is honest: the best methods triangulate with sub-pixel precision using known cameras, while "our approach relies on regression, which is known to be less accurate". A network that outputs coordinates has nothing forcing its rays to intersect exactly.

## When to use DUSt3R, and when not
page: 16
quote: Crops are centered so that the principal point is always centered in the training pairs
tag: Caveat
topic: Limits

The limits, gathered from across the paper:

- **One camera model, assumed.** Focal recovery assumes a centred principal point and square pixels; training crops are centred to keep it so. Fisheye or heavily cropped images are outside what was trained.
- **Static, opaque scenes.** One surface per pixel, nothing moving between the two shots.
- **No scale.** Every output is relative.
- **$N^2$ pairs** for multi-view reconstruction, at 512 px maximum resolution.

DUSt3R gets a usable 3D model and cameras from photos that classical pipelines reject. When the photos are good and precision matters, the classical pipeline, perhaps initialized from DUSt3R's cameras, is still the tool.
