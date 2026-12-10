Notes for DUSt3R (Wang, Leroy, Cabon, Chidlovskii, Revaud; CVPR 2024). Page numbers follow the arXiv v3 PDF.
Format is described at the top of lib.js; run `node tools/check.mjs dust3r` after editing.

## The classical pipeline, and why it breaks
page: 2
quote: an MVS algorithm is only as good as the quality of the input images and camera parameters
tag: Context
topic: Background

Reconstructing a scene from photos has traditionally been a chain of separate steps. The vocabulary:

- **Intrinsics**: a camera's internal geometry. Mainly the **focal length** (how strongly it magnifies) and the **principal point** (where the optical axis hits the image). They turn a pixel into a ray direction.
- **Extrinsics** or **pose**: where the camera was and which way it pointed, a rotation and a translation.
- **Structure-from-Motion (SfM)**: match keypoints across images, then solve for poses (and often intrinsics) plus a sparse 3D point cloud. COLMAP is the standard tool.
- **Bundle adjustment (BA)**: SfM's final step. It moves cameras and points together to minimize **reprojection error**, the pixel distance between where each 3D point projects and where it was detected.
- **Multi-View Stereo (MVS)**: with cameras known, triangulate every pixel to get dense geometry.

Each step takes the previous one's output as truth. If SfM fails (few views, shiny surfaces, little camera motion, as the introduction lists), nothing downstream works. That is the sentence quoted here.

DUSt3R replaces the chain with one network that takes **two images and nothing else**, not even intrinsics, and outputs dense 3D for both. Cameras, depth and matches are read off that output afterwards. "Inconvenient photos" is the use case: a few snapshots from unknown phones, at angles SfM would not accept.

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

Two assumptions come with it, stated on this page: every pixel sees exactly **one** surface point (no glass, no smoke), and the scene is the same in both photos.

## Both pointmaps in camera 1's frame
page: 4
quote: both pointmaps are expressed in the same coordinate frame of I1
tag: Core idea
topic: Representation

The network outputs two pointmaps, one per image, and **both use the first camera's coordinates**: $X^{1,1}$ for image 1 and $X^{2,1}$ for image 2, written in camera 1's frame. (Notation: $X^{n,m}$ is image $n$'s points in camera $m$'s frame.)

This is where the camera pose goes. Image 2's points come out already moved into camera 1's frame, so the relative pose is implicit in the output: run the pair the other way round, get $X^{2,2}$, and the rigid transform between $X^{2,2}$ and $X^{2,1}$ *is* the pose. Same scene, two point clouds, already aligned: matching is a nearest-neighbour search in 3D.

The same network does single images. Feed $F(I, I)$, the same photo twice, and the two outputs coincide: a monocular depth estimator for free ([depth results](#depth-zero-shot-and-close-to-supervised)).

The scale is unknown and stays unknown. Two photos cannot tell a dollhouse from a house, and the loss is [scale-normalized](#a-plain-3d-loss-made-scale-free-plus-learned-confidence) for that reason.

## Two ViT branches that talk through cross-attention
page: 4
quote: each token of a view attends to all other tokens of the other view
tag: Method
topic: Architecture

The architecture (Fig. 2):

1. **Encoder, shared.** Each image is cut into patches and run through the same ViT-Large, separately. Weight sharing makes the two encodings comparable.
2. **Decoder, two branches.** Each branch is a ViT-Base whose blocks do self-attention within its own view, then **cross-attention** to the other view's tokens, then an MLP. Looking at the other image in every block is where correspondence and relative geometry get worked out.
3. **Heads.** Branch 1 predicts $X^{1,1}$ and a confidence map; branch 2 predicts $X^{2,1}$ and its confidence. The heads differ because their jobs differ: branch 2 must also apply the pose. The final model uses a DPT head, a dense-prediction decoder that upsamples tokens back to pixels.

What is absent matters as much: no epipolar geometry, no cost volume, no camera model. The paper says so directly: "pointmaps do not necessarily correspond to any physically plausible camera model". Geometric consistency is learned from training targets that have it.

The two-branch, cross-attending layout is not new here. It is CroCo's, and that is deliberate ([next note](#croco-pretraining-mae-with-a-second-view)).

## CroCo pretraining: MAE with a second view
page: 4
quote: heavily benefit from CroCo pretraining
tag: Context
topic: Pretraining

**CroCo** (cross-view completion; Weinzaepfel et al., 2022, same Naver Labs group) is the self-supervised pretraining DUSt3R starts from. It is [MAE](mae/) with a twist:

- MAE hides most patches of one image and reconstructs them from the few that remain ([the encoder never sees a mask token](mae/#the-encoder-never-sees-a-mask-token)).
- CroCo hides most patches of image 1 and gives the decoder a **second, unmasked image of the same scene from another viewpoint**. Filling in the gaps well means working out which part of image 2 corresponds to each missing patch, and how the viewpoint change warps it.

No labels are involved, only pairs of overlapping photos. The pretext task makes the network learn correspondence and rough 3D, which is DUSt3R's job too. Hence the identical architecture: DUSt3R swaps CroCo's pixel-reconstruction head for a pointmap head and fine-tunes the whole thing on 3D targets. The weights come from CroCo v2 (Table 7, page 17).

**How much it matters** (ablations in Tables 1–3, pages 8–9):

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

**Confidence.** Some pixels cannot be predicted (sky, glass, regions only one image sees). The network outputs a confidence $C_i > 1$ per pixel and the loss becomes

$$
\mathcal{L}_{\text{conf}} = \sum_{v} \sum_{i \in D_v} C_i^{v,1}\, \ell_{\text{regr}}(v, i) - \alpha \log C_i^{v,1}
$$

Why this works: for a pixel with expected error $\ell$, the loss in $C$ is $C\ell - \alpha \log C$, minimized at $C = \alpha / \ell$. So the network learns to output **the inverse of its own expected error**, with no confidence labels. Where the error is large it pays little for it; the $\log$ term stops it from setting every $C$ low. $C = 1 + e^{\tilde C}$ keeps it above 1, which, as the paper puts it, forces the network to attempt even the hard regions.

The confidence maps are used everywhere downstream: weighting the focal and pose solvers, the [global alignment](#many-images-align-pointmaps-in-3d-not-pixels-in-2d), and choosing which image pairs overlap.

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

**Relative pose**, in three ways. Classically from matches plus focal. By **Procrustes**: the closed-form best rotation, translation and scale aligning $X^{1,1}$ with $X^{1,2}$; sensitive to outliers. Or robustly by **PnP-RANSAC**: PnP (perspective-n-point) solves a camera pose from known 3D points and their pixels, and RANSAC repeats it on random subsets and keeps the answer most points agree with.

The point of the section is that DUSt3R outputs no cameras, yet all the camera parameters are a short computation away.

## Many images: align pointmaps in 3D, not pixels in 2D
page: 6
quote: contrary to traditional bundle adjustment, this global optimization is fast and simple
tag: Method
topic: Global alignment

The network sees two images at a time. For $N$ images:

1. **Pair graph.** Decide which pairs overlap, using image retrieval or by running every pair through the network (about 40 ms per pair on an H100) and keeping pairs with high average confidence.
2. **Predict** pointmaps for every kept pair $e = (n, m)$, both in camera $n$'s frame.
3. **Align.** Each pair's output is correct up to its own rigid motion and scale. Find one world pointmap $\chi^n$ per image, plus a pose $P_e$ and scale $\sigma_e$ per pair, so that every pair, moved into the world, agrees with the world pointmaps:

$$
\chi^* = \arg\min_{\chi, P, \sigma} \sum_{e \in E} \sum_{v \in e} \sum_{i=1}^{HW} C_i^{v,e} \left\lVert \chi_i^v - \sigma_e P_e X_i^{v,e} \right\rVert, \qquad \prod_e \sigma_e = 1
$$

The product constraint rules out the trivial solution of shrinking everything to zero.

**Against bundle adjustment.** BA minimizes 2D reprojection error over sparse matched keypoints. This minimizes 3D distance over every pixel, with no matching step, by plain gradient descent: a few hundred steps, seconds on a GPU. To get cameras, write $\chi$ through a pinhole model ($\chi^n = P_n^{-1} h(K_n^{-1}[iD;\, jD;\, D])$) and optimize $K_n$, $P_n$ and depth $D_n$ instead. Intrinsics are optimized per image, even for frames from one camera (appendix, page 14).

The cost is in step 2: all-pairs inference grows as $N^2$. The paper's multi-view experiments use 10 frames, 45 pairs.

## Supervised on 8.5M pairs; the self-supervision is upstream
page: 6
quote: we extract 8.5M pairs in total
tag: Method
topic: Data

"SSL across data sources" is a tempting description of DUSt3R. It is inaccurate. The paper says plainly that the model "is trained in a fully-supervised manner using a simple regression loss" (page 2). Every training pair has ground-truth 3D. What varies across sources is **where that ground truth comes from** (Table 8, page 17):

| dataset | scenes | pairs | ground truth from |
|---|---|---:|---|
| Habitat | indoor, synthetic | 1,000k | rendering |
| Static Thing 3D | objects, synthetic | 337k | rendering |
| BlendedMVS | outdoor, synthetic | 1,062k | rendering of reconstructed meshes |
| MegaDepth | outdoor, real (internet photos) | 1,761k | SfM + MVS reconstruction |
| CO3Dv2 | objects, real video | 941k | SfM reconstruction (COLMAP) |
| ARKitScenes | indoor, real | 2,040k | captured with dedicated sensors |
| ScanNet++ | indoor, real | 224k | captured with dedicated sensors |
| Waymo | outdoor driving, real | 1,100k | captured with dedicated sensors |

The paper's own three-way split (page 2): "synthetically generated, reconstructed from SfM softwares or captured using dedicated sensors". (Page 6 lists MegaDepth twice in its list of eight; Table 8 has it once.)

Where self-supervision does enter:

- **Pretraining.** The starting weights come from [CroCo](#croco-pretraining-mae-with-a-second-view), trained on unlabeled image pairs.
- **Confidence** is learned [without labels](#a-plain-3d-loss-made-scale-free-plus-learned-confidence).
- **Pair mining** uses off-the-shelf retrieval and matching, the classical machinery.

There is an irony worth noticing: for MegaDepth and CO3D the targets are outputs of the SfM pipeline the paper argues against. On those sources DUSt3R learns to reproduce COLMAP where COLMAP succeeded, and the hope is that it generalizes to the cases where COLMAP fails. Each epoch samples an equal number of pairs from every dataset, so the small sets are not drowned out.

## Pose: a large margin on CO3D, a smaller one on RealEstate10K
page: 7
quote: DUSt3R with global alignment achieves the best overall performance
tag: Result
topic: Evaluation

Multi-view relative pose with 10 random frames per sequence (Table 2, page 8). RRA@15 and RTA@15 are the share of image pairs whose relative rotation or translation direction is within 15°; mAA(30) averages accuracy over thresholds up to 30°.

| | CO3Dv2 RRA@15 | CO3Dv2 mAA(30) | RealEstate10K mAA(30) |
|---|---:|---:|---:|
| COLMAP + SuperPoint/SuperGlue | 36.1 | 25.3 | 45.2 |
| PoseDiffusion | 80.5 | 66.5 | 48.0 |
| DUSt3R, global alignment | **96.2** | 76.7 | **67.7** |

The classical pipeline collapses on 10 frames spread around an object, which is the case DUSt3R was designed for. Two qualifications:

- **CO3D is partly in-domain.** DUSt3R trained on 50 sequences per CO3D category, under 7% of CO3D's full training set, so the test videos are new but of the same kind (appendix, page 15).
- **RealEstate10K is apples to oranges, in DUSt3R's favour.** The PoseDiffusion number is from a model trained on CO3D. Trained on RealEstate10K, PoseDiffusion reaches about 80 (Table 5, page 15), above DUSt3R's 67.7. The paper's argument is that DUSt3R never saw RealEstate10K either, which is fair for a zero-shot claim but not a win over a specialist.

**Visual localization** (Table 1) has a similar shape. DUSt3R, "never trained for visual localisation", is competitive on 7Scenes and Cambridge, but it uses the query camera's known intrinsics and the database image's ground-truth 3D for scale. Without the known focal length (Table 6, page 16), outdoor errors grow several-fold, which the appendix attributes to sparse ground truth on Cambridge.

## Depth: zero-shot, and close to supervised
page: 8
quote: normalize predictions using the medians of the predicted depths
tag: Result
topic: Evaluation

**Monocular**, by feeding $F(I, I)$ (Table 2): AbsRel, the mean of $|y - \hat y|/y$, lower is better.

| | trained on target? | KITTI | NYUv2 | TUM |
|---|---|---:|---:|---:|
| DPT-BEiT | supervised on each | 9.45 | 5.40 | 10.45 |
| SlowTv (previous zero-shot best) | no | (6.84)* | 11.59 | 15.02 |
| DUSt3R 512 | no | 10.74 | 6.50 | 14.17 |

*SlowTv trains on KITTI. DUSt3R is clearly better than earlier zero-shot and self-supervised models, and within a point or so of the supervised ones on KITTI and NYUv2. "On par" in the text is slightly generous; "close, without target-domain training" is accurate.

**Multi-view depth** (Table 3, page 9): DUSt3R uses no camera poses at all and still has the best average (relative error 4.73) among learned methods, including those given ground-truth poses (Robust MVD, 6.3). COLMAP, given intrinsics, is far better on DTU (0.7 vs 3.52) and has the higher inlier ratio on average (67.8 vs 64.5), at about 3 minutes per scene against 0.13 s.

The sentence quoted here applies to everything above: DUSt3R's depth is defined only up to scale, so each prediction is rescaled to match the ground-truth median before scoring. That is the normal protocol for scale-free methods, but it means none of these numbers is a metric depth.

## Close is not precise: 1.7 mm on DTU against 0.3 mm
page: 9
quote: we reach an average accuracy of 2.7mm
tag: Caveat
topic: Limits

DTU is a lab benchmark of objects photographed with calibrated cameras. Average distance between reconstruction and ground truth (Table 4), in mm:

| | cameras given | accuracy | completeness | overall |
|---|---|---:|---:|---:|
| GeoMVSNet (best learned MVS) | yes | 0.33 | 0.26 | 0.30 |
| Gipuma (handcrafted) | yes | 0.28 | 0.87 | 0.58 |
| DUSt3R 512 | no | 2.68 | 0.81 | 1.74 |

About **8 to 10 times worse in accuracy** and about 6 times worse overall than the best methods given the cameras. The paper's explanation, on pages 8–9, is honest: the best methods triangulate with sub-pixel precision using known cameras, and "our approach relies on regression, which is known to be less accurate". A network that outputs coordinates has no mechanism forcing its rays to intersect exactly.

The rest of the limits, gathered from across the paper:

- **One camera model, assumed.** Focal recovery assumes a centred principal point and square pixels; training crops are centred to keep it so (page 16). Fisheye or heavily cropped images are outside what was trained.
- **Static, opaque scenes.** One surface per pixel, nothing moving between the two shots.
- **No scale.** Every output is relative.
- **$N^2$ pairs** for multi-view reconstruction, at 512 px maximum resolution.

The practical reading: DUSt3R gets a usable 3D model and cameras from photos that classical pipelines reject. When the photos are good and precision matters, the classical pipeline, perhaps initialized from DUSt3R's cameras, is still the tool.
