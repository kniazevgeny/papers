Notes for MAE (He, Chen, Xie, Li, Dollár, Girshick, 2021). Format is described at the top of lib.js;
run `node tools/check.mjs mae` after editing.

## A different pretext task, and two changes of yardstick
page: 1
quote: we mask random patches of the input image and reconstruct the missing pixels
tag: Context
topic: Background

The papers before this one in the library ([SimCLR](simclr/), [MoCo](moco/), [BYOL](byol/), [SimSiam](simsiam/)) share one task: make two augmented views of an image agree. MAE, from largely the same FAIR group a year after SimSiam, uses another. Hide most of one image and predict what was hidden.

Before comparing any number here with the earlier papers, note two changes that happen together:

- **Backbone:** ViT-Large, about 12 times the parameters of the ResNet-50 used so far.
- **Yardstick:** accuracy after **fine-tuning the whole network with labels**, where the earlier papers led with a linear probe on frozen features.

BYOL's 74.3% and MAE's 85.9% do not measure the same thing. [The caveat on page 7](#frozen-features-are-the-weak-spot) is about that.

## Why masking lagged in vision: three answers
page: 1
quote: what makes masked autoencoding different
tag: Context
topic: Background

The idea is BERT's, and it is older than BERT in vision (denoising autoencoders, context encoders). The introduction asks why it had not worked as well for images, and gives three answers:

1. **Architecture.** Convolutions have no natural way to skip missing patches or mark them. Vision Transformers do.
2. **Information density.** [The next note](#images-are-redundant-so-hide-most-of-them).
3. **The decoder.** Predicting a word is a semantic task. Predicting pixels is not, so what sits between the representation and the pixels [matters](#the-decoder-as-a-disposable-buffer).

## Images are redundant, so hide most of them
page: 1
quote: Information density is different between language and vision
tag: Core idea
topic: Masking

MAE hides 75% of an image where BERT hides 15% of the words, because a missing word needs the sentence's meaning while a missing patch mostly does not. Sky continues as sky and an edge continues as an edge. With a few patches hidden, the network can fill them from their neighbours by interpolation and learn only texture statistics.

The fix is to remove the neighbours. With **75% hidden**, most of what surrounds a hidden patch is hidden too. Copying from next door no longer gets far, and doing well means working out what is in the picture from scattered fragments. The reconstructions on pages 2 and 3 show the result: blurry, sometimes wrong in detail, but plausible as whole objects and scenes.

## The redundancy argument is an intuition
page: 4
quote: We hypothesize that this reasoning-like behavior
tag: Caveat
topic: Masking

The case for hiding 75% is an intuition supported by an ablation ([masking ratio](#the-ratio-matters-for-the-probe-far-more-than-for-fine-tuning)). The paper does not measure redundancy. The low-ratio end of that ablation does fit it: at 10–30% the task is easy and the frozen features are poor.

The same reasoning says the right ratio depends on the signal. Any new kind of data needs its own sweep, which the [Universal Brain Model](universal-brain/#a-masked-autoencoder-that-reads-a-quarter-of-the-window) inherits at 75% without one.

## The encoder never sees a mask token
page: 3
quote: Masked patches are removed; no mask tokens are used.
tag: Method
topic: Architecture

A 224-pixel image is cut into $14 \times 14 = 196$ patches of 16 × 16 pixels.

1. **Shuffle and drop.** Keep a random 49 patches (25%).
2. **Encode** those 49 with the full ViT-L. The other 147 never enter it.
3. **Fill in.** Put the 49 encoded tokens back in place, and put a single shared, learned *mask token* in each of the 147 empty positions. Add position embeddings so each mask token knows where it is.
4. **Decode** all 196 with a small transformer (8 blocks, 512 wide, 9% of the encoder's compute per token) and predict pixels.

After pretraining the decoder is thrown away, and the encoder is run on all 196 real patches.

![A made-up abstract image in 64 patches, not 196. A random 75% are hidden, and the encoder gets only the visible 16, with no mask tokens. The decoder puts the encoded tokens back in place, adds the shared mask token at each hidden position, and predicts pixels there. The prediction drawn here is just a smoothing of the visible colors, not a model's output, and the position embeddings are not shown.](anim/masking.webm)

## Leaving mask tokens out pays twice
page: 5
quote: An important design of our MAE is to skip
tag: Result
topic: Architecture

BERT and BEiT feed mask tokens to the encoder. Moving them to the decoder pays twice (Tables 1c and 2):

- **Speed.** A quarter of the tokens means a quarter of the MLP work and a sixteenth of the attention pairs. The whole ViT-L run is 2.8 times faster (15.4 h against 42.4 h), and uses much less memory.
- **Accuracy.** An encoder trained on inputs that are three-quarters mask tokens is then used on inputs with none. Removing them closes that train/use mismatch, worth 14 points on the linear probe (73.5 against 59.6), and 0.7 on fine-tuning.

## One train/use mismatch remains
page: 1
quote: the decoder is discarded and the encoder is applied to uncorrupted
tag: Caveat
topic: Architecture

This is my observation, not the paper's. In pretraining the encoder only ever sees 49 scattered patches, and afterwards it gets all 196.

Fine-tuning can absorb that. A frozen encoder cannot, which may be part of [why frozen features lag](#frozen-features-are-the-weak-spot).

## The target is raw pixels, and only the hidden ones
page: 4
quote: We compute the loss only on masked patches
tag: Math
topic: Loss

With $M$ the set of masked patches, $x_i \in \mathbb{R}^{768}$ the pixels of patch $i$ ($16 \times 16 \times 3$) and $\hat x_i$ the decoder's output:

$$
\mathcal{L} = \frac{1}{|M|} \sum_{i \in M} \big\lVert \hat x_i - \tilde x_i \big\rVert_2^2, \qquad \tilde x_i = \frac{x_i - \mu_i}{\sigma_i}
$$

$\mu_i$ and $\sigma_i$ are the mean and standard deviation of that patch's own pixels. This per-patch normalization is the variant behind the headline results (the ablation tables use plain pixels). It takes each patch's brightness and contrast out of the target and leaves its local structure.

Putting the loss on visible patches too costs about 0.5 points. The footnote calls the choice "purely result-driven".

## Normalized pixels match tokens
page: 6
quote: This tokenization improves fine-tuning accuracy by 0.4% vs. unnormalized pixels
tag: Result
topic: Loss

Table 1d (page 5) compares reconstruction targets:

- **Tokens buy nothing.** BEiT predicts discrete codes from a separately trained tokenizer, itself trained on 250M images. Normalized pixels match it with no tokenizer: 85.4 fine-tuned against 85.3, and better on the probe, 73.9 against 71.6.
- **High frequencies help.** Dropping them (PCA) hurts and emphasizing them (normalization) helps, 84.6 and 85.4 against 84.9 for plain pixels. That runs against the usual worry that pixel losses waste capacity on detail.

## No collapse to discuss
page: 4
quote: Our loss function computes the mean squared error (MSE)
tag: Context
topic: Loss

A constant output does not minimize a reconstruction loss, so MAE has nothing to collapse to.

The machinery of [BYOL](byol/#not-gradient-descent-on-any-single-loss) and [SimSiam](simsiam/#one-operation-separates-learning-from-collapse) (predictor, stop-gradient, momentum) has no counterpart here.

## The ratio matters for the probe far more than for fine-tuning
page: 4
quote: The optimal ratios are surprisingly high.
tag: Result
topic: Masking

Figure 5 has two plots, one for fine-tuning and one for the linear probe, and they tell different stories.

- **Fine-tuning is nearly flat.** Everything from 40% to 80% is within half a point, and even 10% (83.2, read off the plot) beats training from scratch (82.5).
- **The linear probe swings by 19 points**, from 54.6 at 10% to 73.5 at its 75% peak.

So "75% is optimal" is mostly a statement about the frozen features. For the fine-tuned number that the paper leads with, the ratio is a loose choice. 75% sits at the high end of what works, and the high end is where the speedup is: the encoder's cost falls with every patch removed.

## Random patches, not a grid or blocks
page: 6
quote: We also study grid-wise sampling, which regularly keeps
tag: Result
topic: Masking

*How* the patches are chosen matters as well as how many (Table 1f, page 5). Keeping a regular grid of every fourth patch gives sharper reconstructions and worse features (66.0 on the probe). Removing large blocks at 75% is too hard (63.9). Uniform random sits between.

Reconstruction quality is not the thing being optimized.

## The decoder as a disposable buffer
page: 5
quote: A sufficiently deep decoder is important for linear probing.
tag: Result
topic: Architecture

Table 1a varies the decoder depth. The linear probe climbs from 65.5 with one block to 73.5 with eight; fine-tuning stays within half a point throughout.

The authors' explanation: the last layers of any autoencoder specialize in producing pixels. If the decoder is one block, that specialization has to happen in the encoder's last layers, and the features taken from them are about pixels. A deeper decoder does that work itself and leaves the encoder's output more abstract.

Fine-tuning barely moves, for the reason the paper gives: fine-tuning rewrites the encoder's last layers anyway. One decoder block is enough for 84.8%.

## SimCLR's projection head, again
page: 5
quote: leaving the latent representations at a more abstract level
tag: Context
topic: Architecture

The deep decoder is [SimCLR's projection head](simclr/#why-throw-away-the-projection-head) again. There, a small MLP between the representation and the contrastive loss absorbed the invariances the loss demands. Here a small transformer between the representation and the pixel loss absorbs the pixel detail.

In both, the module nearest the loss is trained and then discarded.

## Almost no augmentation needed
page: 6
quote: Our MAE works well using cropping-only augmentation
tag: Result
topic: Augmentation

Table 1e (page 5) varies the pretraining augmentation. The default is a random resized crop and nothing else: 84.9 fine-tuned, 73.5 on the linear probe.

Compare the two-view methods under crops alone: BYOL loses 13 points and SimCLR 28 ([the BYOL note](byol/#less-sensitive-to-augmentation-not-free-of-it); the paper cites the same figures). For those methods the augmentations *are* the task. They define which differences the network must learn to ignore.

## The mask does the job of augmentation
page: 6
quote: The masks are different for each iteration
tag: Core idea
topic: Augmentation

In MAE the task is defined by the mask, and a new random mask on every pass does the job of augmentation. Color jitter even hurts, to 71.9 on the probe. The paper does not say why. A natural guess is that jitter changes the very pixels being predicted.

This property is why the recipe travels. BYOL's conclusion worried that other kinds of data would each need hand-designed augmentations. Masking needs none, so it can be applied where nobody knows what a label-preserving augmentation would be, as in the [Universal Brain Model](universal-brain/#a-masked-autoencoder-that-reads-a-quarter-of-the-window) for brain recordings.

## Augmentation still matters for the probe and for fine-tuning
page: 6
quote: Surprisingly, our MAE behaves decently even if using
tag: Caveat
topic: Augmentation

Limits of "no augmentation":

- Fine-tuning barely cares (−0.9 with none). The linear probe drops 7.8 points without random cropping.
- Augmentation comes back at **fine-tuning** time: RandAugment, mixup, cutmix and label smoothing (Table 9, page 11). The claim covers pretraining.

## Frozen features are the weak spot
page: 7
quote: Our MAE representations are less linearly separable
tag: Caveat
topic: Evaluation

Figure 9 freezes the first layers of ViT-L and fine-tunes only the last few, for MAE and for MoCo v3, a contrastive method.

With nothing tuned the contrastive model is 4.1 points ahead (77.6 against 73.5). Tune one block and MAE is ahead (81.0 against 79.9), and stays there.

How large the frozen-feature gap is:

- MAE's best ViT-L linear probe is 75.8% (Table 12, page 12), still under MoCo v3's 77.6%, and the appendix says so.
- [BYOL reached 74.3%](byol/#74-3-with-a-resnet-50) with a ResNet-50 a twelfth the size. Different architectures, so indicative only.
- MAE's ViT-B gets 68.0%.

## "The linear probe is the wrong test" comes at the weak point
page: 7
quote: misses the opportunity of pursuing strong but non-linear features
tag: Caveat
topic: Evaluation

The paper argues the linear probe "misses the opportunity of pursuing strong but non-linear features". There is something to that, and Figure 9 backs it: one tuned block gets the information out. But it is a change of yardstick where the method is weakest:

- Every headline number needs **labels and a full fine-tuning run**: 50 epochs over all 1.28M labelled ImageNet images for ViT-L.
- The paper has **no few-label experiment**. SimCLR and BYOL both report fine-tuning on 1% and 10% of the labels.
- By this evidence, when the encoder must stay frozen (retrieval, nearest-neighbour search, a cheap probe on a new task), a contrastive model is the safer choice.

## The probe/fine-tune split shows up elsewhere
page: 8
quote: linear probing is not well correlated with transfer learning performance
tag: Context
topic: Evaluation

[SimCLR's note on linear evaluation](simclr/#what-linear-evaluation-measures) pointed ahead to MAE's gap, and [MoCo v2](mocov2/#ten-points-on-imagenet-one-and-a-half-on-detection) showed the two yardsticks disagreeing inside one method.

The same split shows up in the [Universal Brain Model's benchmark](universal-brain/#neuralbench-one-score-per-device), where foundation models often keep less than half of their fine-tuned score under a linear probe.

## What "scalable" was tested on
page: 7
quote: the gain over training from scratch is bigger for higher-capacity models
tag: Caveat
topic: Claims

The title's word is supported on one axis. Subtracting Table 3's from-scratch row from MAE's, the gain from pretraining on ImageNet-1K grows with the model: +1.3 points for ViT-B (86M parameters), +3.3 for ViT-L (304M), +3.8 for ViT-H (632M).

Bigger models gain more, where supervised training on the same images barely improves (82.3 to 83.1 across the three sizes). That is the real finding.

In the authors' favour: the from-scratch baselines are their own strengthened recipe (82.5% for ViT-L against 76.5% in the original ViT paper), so the gains are measured against a harder target than they had to use.

## Model size was scaled, data was not
page: 8
quote: supervised learning in vision may now be embarking on a
tag: Caveat
topic: Claims

What was not varied is **data**. Every MAE in the paper is pretrained on the same 1.28M ImageNet images.

The comparison to the "trajectory" of language models, which scaled data and model size together, is an expectation and not a result here. The [Universal Brain Model](universal-brain/#loss-falls-as-a-power-law-of-model-size) makes the same kind of claim from the same kind of evidence.

## Curated images and long schedules
page: 6
quote: we have not observed saturation of linear probing accuracy even at 1600 epochs
tag: Caveat
topic: Claims

Two more qualifications on the scaling claim:

- **ImageNet is curated.** One object, usually centred, is plausibly a favourable case for "infer the scene from fragments". The paper has no pretraining run on uncurated images.
- **It needs long schedules.** Figure 7: 100 epochs of pretraining gives 82.3% fine-tuned, no better than no pretraining at all, and the probe is still rising at 1600. Epochs are cheap, since the encoder sees a quarter of each image, but the method needs many of them.

## 87.8% on ImageNet, and where the lead comes from
page: 7
quote: we achieve 87.8% accuracy, using only IN1K data
tag: Result
topic: Evaluation

Table 3 compares methods fine-tuned on ImageNet-1K, with pretraining on ImageNet-1K only. One qualification on "only": BEiT's tokenizer was trained on 250M extra images.

- **At ViT-B all four are within 0.8** (DINO 82.8 to MAE 83.6). The method does not separate itself on a small model.
- **At ViT-L** it leads MoCo v3 by 1.8 and BEiT by 0.7 (85.9 against 84.1 and 85.2).
- **87.8%** needs the largest model and 448-pixel fine-tuning. At the standard 224 pixels the figure is 86.9.

## Cheaper to pretrain, and robustness tracks size
page: 7
quote: our MAE’s training time is 31 hours for 1600
tag: Result
topic: Evaluation

Cost, on 128 TPU-v3 cores: 31 hours for 1600 epochs of ViT-L, against 36 hours for 300 epochs of MoCo v3. The pretraining is cheaper than the contrastive alternative despite five times the epochs.

On robustness benchmarks (Table 13, page 12) the fine-tuned MAE models beat the authors' supervised baselines by wide margins at ViT-H. These are also model-size effects: at ViT-B the supervised model is ahead on three of the four test sets.

## Dense tasks: masked pretraining over contrastive
page: 8
quote: Both MAE and BEiT are better than MoCo v3 and MoCo v3 is on par with supervised pre-training.
tag: Result
topic: Transfer

Tables 4 and 5 (COCO detection, ADE20K segmentation) fine-tune a ViT-L backbone end to end. Masked pretraining leads everything else by about 4 points.

MAE reaches 53.3 box AP on COCO and 53.6 mIoU on ADE20K, against 49.3 and 49.9 for supervised pretraining. With a ViT, the contrastive model gains nothing over supervised pretraining on detection or segmentation (MoCo v3: 49.3 and 49.1).

[MoCo's original case](moco/#the-real-headline-transfer) was a win over supervised on exactly these tasks, with ResNets. Here that advantage has moved to the masked models.

## Pixels tie with tokens on dense tasks
page: 8
quote: The pixel-based MAE is better than or on par with the token-based BEiT
tag: Result
topic: Transfer

MAE and BEiT are identical on COCO and 0.3 apart on ADE20K. Pixels do as well as tokens; they do not do better. MAE's case against BEiT is that it is simpler and faster, with no tokenizer to train first.

The gap to supervised also depends on size. With ViT-B, MAE leads supervised by 2.4 AP on COCO and 0.7 mIoU on ADE20K.

Every row was run by the authors with learning rate, weight decay and schedule searched per entry (Appendix A.3), which is the fair way to do it. It is still one group's implementation of all four.
