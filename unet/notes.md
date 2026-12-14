Notes for U-Net (Ronneberger, Fischer and Brox, 2015). Format is described at the top of lib.js;
run `node tools/check.mjs unet` after editing to check tags, anchors, and links.

## Why segmentation needed its own architecture
page: 1
quote: deep convolutional networks have outperformed the state of the art in many visual recognition tasks
tag: Context
topic: Background

In 2015 classification was solved well enough to be boring, but the output of a classifier is one label for a whole image. Biomedical images need a label **per pixel**, and the annotated training sets are tiny.

U-Net inherits from Long et al.'s fully convolutional network: one pass over the whole image, upsampling layers to get the resolution back. The contribution here is the shape of that upsampling path and the training recipe that makes it work on 30 images. The approach it replaced is [the next note](#sliding-windows-slow-and-a-trade-between-context-and-localization).

## Sliding windows: slow, and a trade between context and localization
page: 2
quote: it is quite slow because the network must be run separately for each patch
tag: Context
topic: Background

The state of the art was Ciresan et al. (2012): run a CNN on a small patch around every pixel, in a sliding window.

That works, but it is slow (one forward pass per pixel, with massive overlap recomputed). And it forces an awkward choice: big patches see more context but pool away localization, small patches localize but see nothing.

## Contract for context, expand for localization
page: 1
quote: a contracting path to capture context and a symmetric expanding path that enables precise localization
tag: Core idea
topic: Architecture

The tension the architecture resolves: **knowing what something is requires a large receptive field; knowing exactly where its boundary lies requires high resolution.** Downsampling buys the first and destroys the second.

So do both and join them. The contracting path pools down to a coarse, semantically rich representation. The expanding path upsamples back, and at each resolution it is handed the corresponding feature map from the contracting path, which still has the fine detail that pooling threw away.

## The expanding path is as wide as the contracting one
page: 3
quote: in the upsampling part we have also a large number of feature channels
tag: Core idea
topic: Architecture

The symmetry is the part worth remembering: unlike earlier FCNs, the upsampling path has just as many feature channels as the downsampling path, so context can be carried all the way up to full resolution rather than being added as a thin correction. That is what makes the picture a U.

## The skip connection is the whole trick
page: 2
quote: high resolution features from the contracting path are combined with the upsampled
tag: Core idea
topic: Architecture

Without skips, the decoder has to hallucinate boundaries from a coarse feature map, and the output is blobby. With them, the decoder gets to ask a much easier question: *given this coarse semantic map and these fine local features, where exactly is the edge?*

![A two-level toy U on a made-up 16 × 16 cell (the paper's network pools four times, not twice). Each feature map is drawn as a picture of the cell at that resolution; real maps have 64 to 1024 channels. Upsampling the coarse map alone gives a blurry boundary; the skips hand the decoder the encoder's map at the same resolution. In U-Net the decoder concatenates those features and learns how to combine them; here it simply takes the boundary from the skip.](anim/skip-connections.webm)

This pattern — encode, decode, wire the matching levels together — outlived the paper by a decade. It is the backbone of most dense-prediction and image-to-image models, including the denoising networks inside diffusion models, and it is the architecture behind [CAPSIF:V's voxel model](capsif/#shared-residue-abstraction-different-geometric-biases) in 3D.

## Concatenate, don't add
page: 4
quote: a concatenation with the correspondingly cropped feature map from the contracting path
tag: Method
topic: Architecture

The skip features are *stacked* onto the upsampled ones, not summed into them (as in ResNet-style skips). The following two $3\times3$ convolutions then learn how to weigh encoder detail against decoder context. Summing would force the two to live in the same channels; concatenation lets the network decide.

The same sentence also says the encoder map is [cropped before it is joined](#unpadded-convolutions-force-a-crop).

## Unpadded convolutions force a crop
page: 4
quote: The cropping is necessary due to the loss of border pixels
tag: Method
topic: Architecture

The convolutions are unpadded, so each one shrinks the map by 2 pixels. The encoder map at a given level is therefore larger than the decoder map it meets, and has to be center-cropped to fit. Reading Figure 1, this is why $568^2$ meets $392^2$ and not $392^2$ exactly: trace any level and the numbers only line up after the crop.

The counted total is 23 convolutional layers: 18 of the $3\times3$ convolutions, 4 up-convolutions, and the final $1\times1$ that maps 64 channels to one score per class.

## No padding, so tile with mirrors
page: 3
quote: the missing context is extrapolated by mirroring the input image
tag: Method
topic: Inference

Because only the valid part of each convolution is kept, the network only predicts pixels for which the **full context was actually present in the input**. A $572\times572$ input yields a $388\times388$ segmentation.

That is a deliberate trade. It means large images cannot be fed in whole (GPU memory), so they are cut into tiles — and the tiles must *overlap*, because each tile's prediction is smaller than the tile itself. For pixels at the edge of the whole image there is no surrounding data at all, so the input is extended by mirroring. Zero-padding would announce a fake black border to the network; a mirror looks like plausible tissue.

## Batch size 1, momentum 0.99
page: 4
quote: we favor large input tiles over a large batch size
tag: Method
topic: Training

The training setup follows from the same logic as the tiling: with unpadded convolutions the useful output per image is small, so they favour one big tile per step over a batch of small ones, with batch size 1 and momentum 0.99 so that the update still averages over many recent samples.

## The loss: softmax cross-entropy, with a weight per pixel
page: 4
quote: The energy function is computed by a pixel-wise soft-max over the final feature map combined with the cross entropy loss function
tag: Math
topic: Loss

The final $1\times1$ convolution gives $K$ activations $a_k(x)$ at each pixel $x$. Softmax over channels,

$$
p_k(x) = \frac{\exp(a_k(x))}{\sum_{k'=1}^{K}\exp(a_{k'}(x))},
$$

turns them into class probabilities, and the loss sums per-pixel cross-entropy against the true label $\ell(x)$, weighted by a map $w(x)$:

$$
E = \sum_{x\in\Omega} w(x)\,\log\big(p_{\ell(x)}(x)\big).
$$

Read it as "the same classification loss you already know, applied independently at every pixel, with some pixels counted more heavily than others".

## The printed loss has no minus sign
page: 4
quote: The cross entropy then penalizes at each position the deviation
tag: Caveat
topic: Loss

Two honest caveats about the printed equation: as typeset in the paper it has **no minus sign**, so taken literally it would be maximized rather than minimized — the intended quantity is the negative log-likelihood. And the independence across pixels means nothing in the loss encourages the output to be spatially coherent; the smoothness of U-Net's masks comes from the architecture, not the objective.

## The weight map is how touching cells get separated
page: 5
quote: to force the network to learn the small separation borders that we introduce between touching cells
tag: Math
topic: Loss

$w(x)$ does two jobs at once:

$$
w(x) = w_c(x) + w_0\cdot\exp\left(-\frac{\big(d_1(x)+d_2(x)\big)^2}{2\sigma^2}\right)
$$

- $w_c$ balances class frequencies, the standard fix for "mostly background".
- The second term is the interesting one. $d_1$ and $d_2$ are the distances to the nearest and second-nearest cell border, so $d_1+d_2$ is small exactly in the **thin gap between two adjacent cells**. With $w_0=10$ and $\sigma\approx5$ px, pixels in those gaps count up to ten times more than ordinary ones.

The network is thus paid handsomely for getting a few hundred hard pixels right.

## Explicit reweighting, before Dice
page: 5
quote: compensate the different frequency of pixels from a certain class
tag: Math
topic: Loss

The weight map is a precursor of the same instinct behind [CAPSIF's Dice loss](capsif/#dice-avoids-the-easy-majority-class-answer): when the pixels you care about are rare, a plain average over pixels will not find them. The difference is that Dice reweights implicitly through the metric, while U-Net reweights explicitly and geometrically, using the ground truth's own layout.

## Elastic deformation is the augmentation that matters
page: 6
quote: random elastic deformations of the training samples seem to be the key concept
tag: Method
topic: Augmentation

30 training images. The claim is that you can still train a 23-layer network, provided the augmentations match the variation the domain actually has — and for tissue, that variation is **deformation**, not just shift and rotation. Displacement vectors are sampled on a coarse $3\times3$ grid with 10-pixel standard deviation and interpolated bicubically, producing smooth warps.

The framing is the same one [SimCLR made explicit five years later](simclr/#the-core-idea-in-one-line): augmentations tell the network which differences should not change its answer. Here the invariance is supervised rather than contrastive, and the choice is domain knowledge — squeeze a cell and it is still the same cell. [CAPSIF:V applies the identical reasoning with random rotations](capsif/#augmentation-approximates-a-symmetry-the-graph-builds-in), because a voxel grid has no built-in notion of orientation.

## The EM challenge result
page: 6
quote: achieves without any further pre- or postprocessing a warping error of 0.0003529
tag: Result
topic: Evaluation

On the ISBI 2012 EM segmentation challenge, trained on 30 images, U-Net took the top warping error, ahead of the sliding-window network of Ciresan et al. (0.000420). The clause worth noticing is "without any further pre- or postprocessing": competing entries fed the probability maps through dataset-specific post-processing, and the paper's own footnote records that one such entry submitted 78 different solutions to get its number.

The prediction averages 7 rotated versions of the input — a test-time augmentation, so the single-pass number would be somewhat worse.

## Which error you read changes the ranking
page: 6
quote: human values ** 0.000005 0.0021 0.0010
tag: Caveat
topic: Evaluation

Table 1 is sorted by warping error, and U-Net is first by that metric — 0.000353 against DIVE-SCI's 0.000355, a gap of under 1%. On **rand error** the ordering changes: DIVE-SCI is better (0.0305 vs 0.0382), and IDSIA-SCI, ranked 10th in the table, is better still at 0.0189. On pixel error, four entries beat U-Net.

The three metrics reward different things — warping error cares about topological mistakes (splits and merges), pixel error about raw per-pixel agreement — so "new best score" is a statement about one of them. The human row is also a useful anchor: at 0.000005 warping error, humans are roughly 70 times better than the winning network, so this is not a solved task in 2015.

## Cell tracking: a large margin, on two small datasets
page: 7
quote: u-net (2015) 0.9203 0.7756
tag: Result
topic: Evaluation

On the ISBI 2015 cell tracking challenge the margins are wide: IOU of 92.0% vs 83% for the runner-up on PhC-U373, and 77.6% vs 46% on DIC-HeLa. The second number is the striking one — differential interference contrast images are genuinely hard, and nearly doubling the runner-up's overlap is not a tuning-level difference.

Keep the scale in mind: these models were trained on 35 and 20 partially annotated images respectively, and the test sets are correspondingly small. The result demonstrates that the recipe works in the few-annotation regime it was designed for; it is not a measurement on a large, diverse population of microscopy data.

## Per-pixel labels are not objects
page: 3
quote: the separating background labels between touching cells obtain a large weight in the loss function
tag: Caveat
topic: Scope

U-Net outputs a class probability per pixel, not *instances*. Figure 3d shows the consequence: the way two touching HeLa cells become two cells is that a thin background border is drawn between them in the ground truth and then weighted heavily in the loss, after which connected components are read off the thresholded map.

That works, and it is cheap, but it is a workaround rather than instance segmentation. If the border is predicted with a single gap, two cells merge into one object; the pixel-level metrics barely move while the object count is now wrong. This is exactly the failure mode warping error was designed to catch, and the reason later work (Mask R-CNN, StarDist, Cellpose) went back to modelling instances explicitly.

## Where this goes next: 3D, and protein pockets
page: 8
quote: it only needs very few annotated images
tag: Context
topic: Lineage

The architecture transfers almost unchanged to volumes. Çiçek et al. (2016) published 3D U-Net the following year from the same group: $3\times3\times3$ convolutions, $2\times2\times2$ pooling, batch normalization in place of dropout, same U with same skips. Everything above applies, with one cost — memory and compute grow with the cube of the input edge, so 3D U-Nets work on a bounded volume rather than an arbitrarily large image.

## A voxel grid caps the protein size
page: 8
quote: We are sure that the u-net architecture can be applied easily to many more tasks
tag: Context
topic: Lineage

The bounded volume of a 3D U-Net is exactly the constraint [CAPSIF:V runs into](capsif/#why-the-voxel-win-does-not-settle-the-architecture-question): a protein is rasterized onto a fixed 3D grid, segmented by a voxel U-Net at 102M parameters, and the grid size caps the protein size the model can accept. The alternative — keep the residues as a graph and never quantize space — is [the equivariant route](egnn/). Reading those two papers after this one, the useful question is not which architecture is better in general, but what each one does with the empty space around the thing you are trying to find.
