Notes for Universal Brain Model (Banville, d'Ascoli, Dahan, Gadonneix, Aristimunha et al., Meta FAIR, 2026).
Format is described at the top of lib.js; run `node tools/check.mjs universal-brain` after editing to check
tags, anchors, and links.

## Five devices, five research communities
page: 1
quote: This technical diversity has led clinical and cognitive neuroscience to a scattered set of practices, datasets and models
tag: Context
topic: Background

The five recording devices fall into two physical families, and the split shows up everywhere in the design.

| Device | What it records | Time | Space |
|---|---|---|---|
| **EEG** | voltage at the scalp from synchronized cortical currents | ms | cm, blurred by the skull |
| **MEG** | the magnetic field of the same currents, from a helmet of sensors | ms | sharper than EEG |
| **iEEG** | voltage from electrodes inside the skull of surgical patients (sEEG, ECoG, DBS) | ms | mm or finer, but only where clinicians implanted |
| **fMRI** | blood oxygenation (BOLD) across the whole brain | seconds, lagging the neurons | mm |
| **fNIRS** | the same blood signal, from near-infrared light between a source and a detector on the scalp | seconds | cm, outer cortex only |

## Fast electrical, slow hemodynamic
page: 2
quote: with temporal resolutions ranging from milliseconds
tag: Context
topic: Background

EEG, MEG and iEEG are **electrical and fast**; fMRI and fNIRS are **hemodynamic and slow**.

Sampling rates run from 1 Hz to 500 Hz, and layouts from a dozen electrodes to 91,000 fMRI grayordinates, with a different montage in nearly every dataset.

## Until now, one model per device
page: 2
quote: most models focus on a single domain or device at a time
tag: Context
topic: Background

That variety is why earlier foundation models mostly took one device each (LaBraM and REVE on EEG, BrainBERT on iEEG, CortexMAE on fMRI). It is also why MEG and fNIRS, with little public data ([about 1.5k hours each](#fourth-root-sampling-flattens-a-40-to-1-imbalance)), lag behind.

The introduction also names an open question this paper answers for its own model: benchmarks had not settled whether pretraining helps at all over task-specific networks ([it does here](#what-each-ingredient-buys)).

## How far the five-modality claim goes
page: 1
quote: the first foundation model to unify five major modalities of human brain recording
tag: Caveat
topic: Claims

Take the two words separately, starting with **"first."** By the paper's own survey (Appendix C.1), earlier multi-device models cover two or three devices: BrainOmni (EEG, MEG), DIVER-1 (scalp and intracranial EEG), Brain-OF (fMRI, EEG, MEG). None has all five, and fNIRS is new to the set.

The claim rests on that survey being complete in a field with dozens of 2026 preprints; I could not check it independently. The other word, ["unify"](#what-unify-shares-and-what-it-does-not), needs more care.

## What "unify" shares, and what it does not
page: 3
quote: and with a learned device embedding
tag: Caveat
topic: Claims

What is shared: one encoder, one objective, one set of hyperparameters. What is not:

- Each device keeps [its own tokenizer](#how-each-device-becomes-1-024-tokens) and a learned device embedding.
- Pretraining "treats each device's recordings separately and no objective asks the representations of two devices recorded at the same time to agree" (Section B.5).
- Joint pretraining beats single-device pretraining by 1.0 point on average, significantly only on MEG and iEEG; fMRI is slightly lower ([ablations](#what-each-ingredient-buys)).
- Feeding two simultaneously recorded devices in one pass beats the better device alone on one of three datasets (Section B.5).

## One architecture, not yet fused devices
page: 7
quote: so that MEG may borrow from the far more abundant EEG
tag: Caveat
topic: Claims

So the supported reading is: one architecture handles five devices and loses nothing by it. "The devices inform each other" is shown mainly for MEG. The authors say as much, calling a cross-device alignment objective "a natural next step".

"Five major modalities" also leaves out spikes, calcium imaging and all animal data (Limitations, p. 12).

## NeuralBench: one score per device
page: 2
quote: normalizes every task between a dummy predictor (0) and a perfect prediction (100)
tag: Method
topic: Benchmark

NeuralBench was an EEG benchmark (Banville et al., 2026; same first author). Here it becomes five per-device benchmarks:

- **74 tasks, 132 task–device pairs, 99 datasets**, in seven categories: Vision, Audition & language, Motor, Executive function, States, Clinical, Traits.
- Each pair has one dataset, one fixed split, one metric, three finetuning seeds.
- **60 baselines**: 40 foundation models with public weights and 20 task-specific networks, plus handcrafted-feature pipelines.

Each task score is rescaled between a dummy predictor (majority class or mean target) and a perfect one:

$$
\tilde s = \mathrm{clip}\!\left(\frac{s - s_{\text{dummy}}}{s_{\text{perfect}} - s_{\text{dummy}}},\ 0,\ 1\right)
$$

then averaged within each category, then across the seven categories. The score is absolute (it does not depend on which other models were run) and is **not comparable across devices**.

## A linear probe often keeps less than half
page: 6
quote: With a linear probe, they often keep less than half
tag: Result
topic: Benchmark

Foundation models are adapted four ways: linear probe, attentive probe, LoRA, full finetuning. Full finetuning is the headline.

One finding holds regardless of who wins: under a linear probe, models often keep less than half of their finetuned score, and the probe ranks them almost independently of finetuning (Kendall $\tau$ of 0.10 on EEG).

It is the point made in [the SimCLR note on linear evaluation](simclr/#what-linear-evaluation-measures), now with a masked autoencoder as the case in hand ([MAE's own version of the gap](mae/#frozen-features-are-the-weak-spot)).

## Tasks with a shortcut are left out
page: 30
quote: position of a window in its run alone, without brain data, predicts the label
tag: Method
topic: Benchmark

The task selection is careful about shortcuts: fMRI tasks whose label can be read from a window's position in the run (94–100% without brain data) are excluded.

[Who built and ran the benchmark](#the-benchmark-and-the-winner-share-authors) is a separate matter.

## A token is one sensor for half a second
page: 3
quote: Recording windows are cut into space-time patches
tag: Core idea
topic: Tokenization

Is "an embedding as the tokenizer" a real thing? Yes. It is the vision-transformer convention, and it is what happens here.

In language models a tokenizer maps text to **integer IDs** from a fixed vocabulary, and an embedding table turns IDs into vectors. A voltage trace has no vocabulary. So the signal is cut into patches and a small network maps each patch straight to a vector. That vector *is* the token. The paper calls the patch-embedding network the "tokenizer". Nothing on the input side is discrete.

A patch is one **spatial unit** (a channel, a cortical area, a source–detector pair) over a short stretch of time.

## Position lives in the token
page: 3
quote: fixed Fourier features of its 3D position
tag: Core idea
topic: Tokenization

What makes the scheme device-agnostic is what gets added to each patch embedding:

$$
\text{token} = \underbrace{f_{\text{device}}(\text{patch})}_{\text{what was recorded}} + \underbrace{\mathrm{Fourier}(x, y, z)}_{\text{where, in MNI space}} + \underbrace{\sin(t)}_{\text{when}} + e_{\text{sensor type}} + e_{\text{device}}
$$

Position is in **one head coordinate system for all devices**, and the transformer treats its input as a set. A 19-electrode clinical EEG and a 306-sensor MEG are then just different numbers of points in the same space, and an occipital electrode sits near an fMRI visual area. No montage needs to be fixed in advance.

## The discrete codes are on the output side
page: 58
quote: but without a tokenizer network
tag: Context
topic: Tokenization

Two things not to confuse the input tokens with:

- The **discrete codes** in this paper are prediction *targets* on the output side ([the quantizer note](#discrete-targets-from-k-means-not-from-a-tokenizer-network)).
- LaBraM, BrainOmni and NeuroRVQ pretrain a separate "neural tokenizer", a [VQ autoencoder](vqvae/#tokens-index-a-learned-table) that emits codes. This model has none.

[GIVT](givt/#discrete-or-continuous-tokens-where-this-leaves-the-question) sets the discrete and continuous options side by side.

## How each device becomes 1,024 tokens
page: 3
quote: A device-specific tokenizer then embeds each patch as a token
tag: Method
topic: Tokenization

Each device gets its own patch length and its own small embedding network (Section A.4 and Table S5, pp. 40–42):

| Device | Input after preprocessing | Spatial unit | Patch | Patch to vector |
|---|---|---|---|---|
| EEG, MEG | 0.1–75 Hz, 200 Hz | channel | 0.5 s (100 samples) | 4 convolutions, then linear |
| iEEG | 0.1–200 Hz, 500 Hz | contact | 0.5 s (250 samples) | its own CNN, same design |
| fMRI | 1 Hz on 91k grayordinates | one of 407 regions (360 cortical areas, 47 subcortical) | 2 s of the region's grayordinates | one rank-64 projection per region, then a shared one |
| fNIRS | HbO and HbR, 0.01–0.5 Hz, 5 Hz | source–detector pair | 2 s, both hemoglobin signals | linear |

## The same token budget for every device
page: 4
quote: Each training example is a window of 8 s
tag: Method
topic: Tokenization

Every device ends up at 1,024 tokens per window:

- Electrical: 8 s window, at most 64 channels, 16 patches each: $64 \times 16 = 1{,}024$.
- Hemodynamic: 16 s window, 128 units, 8 patches each: $128 \times 8 = 1{,}024$.

Channels are robustly scaled and clipped. fMRI and fNIRS are read 5 s after the stimulus, to absorb the hemodynamic lag. Short fNIRS pairs (under 1.5 cm) are dropped.

## Two asymmetries in the tokenizers
page: 4
quote: In the downstream tasks, however, the encoder reads all the
tag: Caveat
topic: Tokenization

fMRI needs a projection **per region** because regions hold different numbers of grayordinates, so "a linear projection" hides 407 of them.

And the 64-channel cap applies to pretraining only. Downstream, the encoder reads every channel of the recording, so it is used on longer, unmasked token sets than it was trained on.

## A masked autoencoder that reads a quarter of the window
page: 3
quote: 75 % of the brain patches of each device are masked at random
tag: Method
topic: Architecture

The recipe is [MAE](mae/#the-encoder-never-sees-a-mask-token) (He et al., 2022) moved from image patches to brain patches. The paper calls the model "a variant of a masked autoencoder".

1. **Mask** 75% of the brain tokens of a window at random.
2. **Encode** only the visible 25% (256 tokens) plus 4 register tokens, with one transformer shared by all devices.
3. **Decode** with a 4-layer transformer, half as wide, that receives the encoded tokens and predicts the targets of the masked ones. It is used in pretraining only.

Because the expensive encoder never sees masked tokens, pretraining is cheap ([see the compute note](#about-590-gpu-hours)).

## Five sizes, and the leaderboard model trained longest
page: 41
quote: Architecture and pretraining. The encoder is a transformer
tag: Method
topic: Architecture

The blocks are Llama-style (RMSNorm, SwiGLU) with bidirectional attention. Position enters only through the token embeddings, with no positional scheme inside attention.

Five encoder sizes run from xtiny (1.6M parameters) to large (308M, width 1024, 24 layers), listed in Table S5 (page 42). The model in every leaderboard is **large**, trained 4.4 times longer than the others (396,000 steps against 90,000).

Downstream, the output is one embedding per brain token, pooled by an attentive probe of 4.2M parameters.

## Two differences from image MAE
page: 3
quote: A 4-layer transformer decoder then predicts the masked brain patches
tag: Method
topic: Architecture

The targets are [mostly discrete codes rather than raw values](#discrete-targets-from-k-means-not-from-a-tokenizer-network), and a [second, always-masked stream](#the-supervised-part-predict-what-the-participant-saw-or-heard) carries the stimulus.

On images, MAE itself found [normalized pixels as good as tokens](mae/#the-target-is-raw-pixels-and-only-the-hidden-ones).

## Discrete targets from k-means, not from a tokenizer network
page: 4
quote: the masked patches are predicted as the discrete codes of a residual vector quantizer
tag: Math
topic: Objective

For EEG, MEG, iEEG and fNIRS the decoder does not regress the waveform. It classifies it.

Z-score the masked patch, $\tilde x = (x - \mu)/\sigma$, then quantize it in $L = 4$ rounds against codebooks $C_1,\dots,C_4$ of $K = 512$ vectors each (2,048 for iEEG):

$$
r_0 = \tilde x,\qquad k_\ell = \arg\min_k \lVert r_{\ell-1} - C_\ell[k] \rVert^2,\qquad r_\ell = r_{\ell-1} - C_\ell[k_\ell]
$$

Each round encodes what the previous one missed. The target is the four indices $(k_1,\dots,k_4)$: four 512-way classifications, or 36 bits describing the shape of a half-second waveform from coarse to fine.

## The brain loss: four classifications plus amplitude
page: 4
quote: Targets are z-scored per patch
tag: Math
topic: Objective

The loss on a masked patch is the cross-entropy on its four codes, plus a small regression to keep its scale:

$$
\mathcal L_{\text{brain}} = \frac{\mathrm{CE}(k_1,\dots,k_4)}{\ln K} + \mathrm{MSE}(\log \sigma)
$$

- Dividing by $\ln K$ puts a uniform guess at 1.
- Z-scoring throws amplitude away, so $\log\sigma$ is regressed as a side target to keep it.
- **fMRI** uses no quantizer: the z-scored patch, its mean and $\log\sigma$ are regressed with MSE. **iEEG** does both.

## The codebooks are k-means prototypes, and untested
page: 4
quote: its codebooks are initialized by k-means
tag: Caveat
topic: Objective

The codebooks are k-means centroids of the z-scored patches themselves, updated for the first 1,000 steps and then frozen. So a "code" is a nearest prototype waveform, and pretraining has one stage, where LaBraM-style models first train a VQ autoencoder.

The usual argument for codes over regression is that MSE on noisy signals rewards predicting a blurry average. The paper does not test it: the quantized targets, the masking ratio and the patch lengths "were fixed during the development of the recipe and are not ablated" (p. 41).

## The supervised part: predict what the participant saw or heard
page: 4
quote: it also predicts their features, which are always fully masked
tag: Core idea
topic: Objective

The "supervised" half of the training has no class labels in it. The supervision is the stimulus, and the stimulus stream is **never visible**.

The encoder sees brain tokens only, and the decoder must regress the stimulus features (MSE) at each time step. So the encoder is trained to carry whatever in the brain signal predicts what was on the screen or in the headphones. It is brain decoding used as a pretraining loss, with large vision, speech and language models as the teachers ([which ones](#three-frozen-models-describe-the-stimulus)).

## Three frozen models describe the stimulus
page: 4
quote: representations of the stimuli by Llama-3.2-3B
tag: Method
topic: Objective

When a study showed images, played audio or presented text, frozen pretrained models describe that stimulus:

- **DINOv2-L** for images and video frames
- **w2v-BERT 2.0** for audio
- **Llama-3.2-3B** for text

Their features (each read at two-thirds depth) are concatenated into one token per 50 ms, with zeros where a modality is absent. These tokens share the brain tokens' time embedding.

## Where the stimulus supervision stops
page: 40
quote: Behavioral and clinical labels are not pretraining targets
tag: Caveat
topic: Objective

- Stimuli exist for only **3% of the pretraining hours**. The sampler raises that to about 25% of windows.
- "Behavioral and clinical labels are not pretraining targets". Diagnosis, sleep stage and movement are learned only at finetuning.
- Several benchmark tasks have the same form as this loss, for example [retrieving an image from its predicted DINOv2 embedding](#image-retrieval-and-typed-sentences). Their test stimuli are held out of pretraining, but the task itself has been rehearsed.

The measured gain is +1.6 points on average ([ablations](#stimulus-targets-help-modestly)).

## Fourth-root sampling flattens a 40-to-1 imbalance
page: 4
quote: Each pool of studies receives shares proportional to the fourth root of their hours
tag: Method
topic: Data

The corpus is 113.1k hours from 526 public studies, and it is lopsided. iEEG has 40 times the hours of fNIRS, from only 4.1k patients, because epilepsy monitoring records for days. Drawing each pool by the fourth root of its hours narrows that:

| Device | Hours | Share of hours | Share of training windows |
|---|---:|---:|---:|
| iEEG | 61.1k | 54% | 30% |
| EEG | 42.3k | 37% | 29% |
| fMRI | 6.5k | 5.7% | 17% |
| MEG | 1.6k | 1.4% | 15% |
| fNIRS | 1.5k | 1.3% | 9% |

## Small devices are revisited many times
page: 4
quote: Within each pool, studies are drawn in proportion
tag: Method
topic: Data

Each device's studies form two pools, with and without stimuli, and a pool's share of windows goes as $\text{hours}^{1/4}$. A 40-fold gap in hours becomes roughly $40^{1/4} \approx 2.5$-fold. Within a pool, studies are drawn by the square root of their size. The same shares weight each device's loss.

The other side of that choice: an hour of MEG is drawn about 19 times as often as an hour of iEEG. Over the headline run ($396{,}000 \times 1{,}024$ windows), by my arithmetic the MEG data is revisited on the order of 85 times and the iEEG data about 4, each time with a new channel subset and mask.

## Pretraining overlaps 37 benchmark pairs
page: 4
quote: To prevent leakage between pretraining and evaluation
tag: Caveat
topic: Data

The datasets of 95 of the 132 benchmark pairs are left out of pretraining entirely. For the other 37 only the test and validation recordings are held out, and 17 of those are MEG tasks, out of 24 (Section C.2).

The "38.1k subjects" figure counts subjects per study, so a person in two studies counts twice.

## First on all five leaderboards
page: 5
quote: NeuralBench score (full finetuning; 0=dummy, 100= perfect) of the ten best
tag: Result
topic: Benchmark

Figure 3a ranks the ten best models on each device, and this model is first on all five.

**The scale.** 100 is a perfect model and the best model on any device sits between 36 and 53. Most of these tasks are far from solved by anyone.

**The gaps.** Two are wide: 11.2 points over PopT on iEEG and 5.8 over GeoNIRS on fNIRS. The other three are 2 to 3 points or less (EEG 2.7, fMRI 2.4, MEG 1.8). The error bars are over three finetuning seeds of a single pretrained model.

**The runner-up on MEG.** REVE was pretrained on EEG only and, under this protocol, still beats every MEG-pretrained model: independent evidence that EEG data transfers to MEG.

## The lead is in perception and action, not diagnosis
page: 4
quote: In the Clinical category, it ranks
tag: Result
topic: Benchmark

By category, the lead is concentrated in decoding what people perceive and do: first on 60% of the Vision, Audition & language, Motor and Executive-function pairs.

In the Clinical category it is first only on fNIRS, and behind NeuroRVQ (EEG), handcrafted features (MEG), BrainBERT (iEEG) and BNT (fMRI). [How the headline counts are built](#how-highest-overall-and-top-3-on-73-are-counted) matters for exactly that reason.

## How “highest overall” and “top-3 on 73%” are counted
page: 4
quote: on 6 of the 28 Traits and Clinical pairs
tag: Caveat
topic: Aggregation

**"Highest overall score on every device"** is five separate numbers, one per device benchmark. There is no cross-device score, and the paper says device scores are not comparable.

Each is a mean over seven categories of equal weight, so a task's weight depends on how crowded its category is: from 1.4% to 14.3% of a device score (p. 32). On iEEG, the single States task weighs as much as all ten Audition & language tasks together.

The authors test this choice. Under five other aggregation rules the model stays first on every device, with one exception: REVE leads MEG when each task's best model sets the ceiling (Section B.7.3). That is a real robustness check in the model's favour.

## "Top-3 on 73%" needs more care
page: 11
quote: the top 3 on 73 % of the 132 task–device pairs
tag: Caveat
topic: Aggregation

- The field differs by device: 23 other models on EEG and 10 on fNIRS, before handcrafted pipelines. Top-3 of 11 is a lower bar than top-3 of 24.
- Ranks ignore margins. The authors note elsewhere that models "often perform close to chance level, and the small test splits prevent a reliable ranking" (p. 12).
- The 73% is given only as a total. I found no breakdown by device or category; it has to be recounted from Figures S3–S7.

## First on about half the tasks
page: 4
quote: Universal Brain Model ranks first on 52 of the 86
tag: Result
topic: Aggregation

The first-place counts are more informative than top-3. First on 52 of 86 perception, motor and executive pairs, 7 of 18 States pairs, and **6 of 28 Traits and Clinical pairs** (median rank 4). That sums to 65 of 132, or 49%. Figure 1 gives another view: averaged over tasks, the model reaches 81–93% of each task's best score.

A fair one-line version: best on average on each device, best on about half the individual tasks, and not the best model for diagnosis or traits.

## Loss falls as a power law of model size
page: 7
quote: The end-of-training losses follow a power law of compute over about two orders of magnitude
tag: Result
topic: Scaling

Five sizes, 1.6M to 308M encoder parameters, are trained on identical data: the same 92M windows and 94B brain tokens each (Section B.3).

- End-of-training validation loss against compute is a straight line in log-log on all five devices ($R^2$ from 0.95 on EEG to 0.996 on fMRI), with no flattening at 308M.
- Lower loss means a higher benchmark score: the two rank the sizes identically on EEG, MEG and fMRI, and nearly so on iEEG and fNIRS.
- Across *other* published models, size barely predicts score (Figure 3b). A clean trend appears only within one family trained one way.

## A model-size law at fixed data
page: 12
quote: brain models could keep improving as the amount of publicly available brain imaging data continues to increase
tag: Caveat
topic: Scaling

Every size sees the same tokens, so compute varies only through parameter count. No experiment varies the amount of pretraining data. "Scale with human brain activity" in the title, and the improvement with more public data quoted here, are extrapolations from the other axis.

- **Five points per fit, one run per size.** The confidence band in Figure 4b has three degrees of freedom.
- The loss axes are not comparable across devices, since each device's loss has [different terms](#the-brain-loss-four-classifications-plus-amplitude).

## About 590 GPU-hours
page: 43
quote: compute: about 590 GPU-hours
tag: Result
topic: Scaling

The model card puts the headline run at about **590 GPU-hours**: 73 hours on 8 H100s. That is small for a 308M-parameter model, and follows from the encoder reading 256 tokens per window.

For comparison, training the baselines on NeuralBench took about 26,000 GPU-hours (Figure S2b, p. 35). Evaluating this model's competitors cost roughly 40 times more than pretraining it. Compute does not look like the binding constraint on a larger version.

## What each ingredient buys
page: 7
quote: our model scores significantly below its pretrained counterpart on every device
tag: Result
topic: Ablations

Three ablations, all on the **base** model at 90,000 steps with full finetuning (Figure 4c–e, Section B.2). Pretraining is most of the story.

Against the same architecture trained from scratch, the pretrained model gains 10.4 points on average, significantly on all five devices, and wins on 112 of 132 pairs. For this model, at least, that answers [the introduction's open question](#until-now-one-model-per-device). The other two ablations: [stimulus targets](#stimulus-targets-help-modestly) and [multi-device training](#multi-device-training-is-nearly-free-and-helps-meg).

Each configuration was pretrained once (model card, p. 43). The confidence intervals resample tasks and finetuning seeds, so they do not cover run-to-run variation in pretraining.

## Stimulus targets help modestly
page: 7
quote: Pairing recordings with what participants saw, heard or read
tag: Result
topic: Ablations

A signal present in 3% of the hours buys 1.6 points, significant on MEG (+2.4) and fMRI (+1.9).

fNIRS shows +2.6 without significance, driven by a +28.8 on its two Vision tasks.

## Multi-device training is nearly free, and helps MEG
page: 7
quote: The joint model is never significantly below models
tag: Result
topic: Ablations

Against training on one device alone, joint training gains 1.0 point on average, significant on MEG (+2.9) and iEEG (+1.4). The joint model is never significantly worse, and fMRI is 0.3 lower.

The authors' explanation for MEG is that it borrows from EEG, which records the same sources. [The batch sizes](#meg-improved-on-fewer-of-its-own-windows) make that more convincing for MEG than for iEEG.

## MEG improved on fewer of its own windows
page: 7
quote: and a fifth of the joint batch
tag: Result
topic: Ablations

The single-device runs use a fifth of the joint batch, about 205 windows per step. In the joint run MEG gets 15% of 1,024, about 154, and iEEG 30%, about 307.

So MEG improved while seeing *fewer* of its own windows, which is real transfer. iEEG improved while seeing about 50% more, and the paper does not separate the two effects.

## Image retrieval and typed sentences
page: 9
quote: Its top-1 accuracy of 6.6, 5.4 and 15.9 % (1 % by chance)
tag: Result
topic: Decoding

The model is finetuned to predict the DINOv2 embedding of the image a participant is looking at, and the nearest of 100 test images is retrieved.

The quoted top-1 accuracies are for EEG, MEG and fMRI. Against one comparator each (NeuroRVQ, Brain-OF, CortexMAE-F) the leads are 1.4 to 2.1 points, all at $p < 0.001$. Keep in view:

- This is **retrieval among 100 candidates**, not reconstruction, and the top pick is wrong 84–95% of the time.
- The comparators are other foundation models. None of the dedicated image decoders cited in the paragraph is run, so "outperforms highly specialized architectures" (abstract) is not what Figure 5a shows for images.
- Predicting DINOv2 features from brain activity is [the pretraining objective itself](#the-supervised-part-predict-what-the-participant-saw-or-heard).

## Typed text is keystroke classification
page: 9
quote: Its median character accuracy is 0.71
tag: Result
topic: Decoding

"Text decoding" means classifying which of 29 keys a healthy participant pressed, from MEG, at known keystroke times. It is motor decoding, not reading out inner speech.

Median character accuracy is **0.71 against 0.63** for Brain2Qwerty v1, and higher for all 23 participants. The pipeline (Section A.6) matters for reading that number:

- The model's features feed **Brain2Qwerty's own sentence transformer**. The result is a backbone swap inside the specialist's design, which the Discussion presents as the intended use.
- Both systems are then corrected by Llama-3.2-3B with a beam search.
- Brain2Qwerty comes from the same group, retrained here on the same 84 training sentences.

The examples in Figure 5 are "among the model's best".

## Seizure detection against a specialist
page: 9
quote: it detects 75 % of each patient’s seizures on average, against 60 % for SeizureTransformer
tag: Result
topic: Clinical

This is the paper's strongest head-to-head with a specialized model. SeizureTransformer won the 2025 Seizure Detection Challenge, and here it is retrained on the same public scalp-EEG corpus with its released code. Both detectors share post-processing and event scoring (SzCORE), and both thresholds are set to one false alarm per hour on a development set.

- **75% vs. 60%** of each patient's seizures detected, over the 34 test patients who had seizures (Wilcoxon $p = 0.03$).
- With thresholds tuned on the test patients instead: 76% vs. 69%, not significant ($p = 0.27$).
- On the 9 test patients absent from the pretraining corpus: 82% vs. 46%, not significant ($p = 0.08$).

## Limits of the seizure result
page: 9
quote: so few patients, neither difference is significant
tag: Caveat
topic: Clinical

- **One significant comparison, at $p = 0.03$.** The other two point the same way without reaching significance.
- The 9 "absent" patients imply the remaining test patients' recordings were in the unlabeled pretraining data. The effect is no smaller on the 9 clean patients, which is reassuring, but 9 is few.
- The detection head looks 60 s around each step and is **not causal** (Section A.6). This is retrospective review of a recording, not a bedside alarm.
- One false alarm per hour is 24 a day per patient.
- The model card puts "clinical diagnosis, monitoring" out of scope.

On the Clinical category as a whole the model does [not lead on EEG](#the-lead-is-in-perception-and-action-not-diagnosis).

## The benchmark and the winner share authors
page: 12
quote: blind, privately held test sets will also be vital to limit overfitting to the benchmark
tag: Caveat
topic: Evaluation

The benchmark's lead author is the model's, four of the five device benchmarks first appear here, and this team ran all 60 baselines. That implies no thumb on the scale, but specific choices were made by an interested party:

- **The rules changed alongside the model.** NeuralBench-EEG v2.0 replaces the aggregate, the headline adaptation and six primary datasets, and drops three diagnosis tasks (Table S3, p. 36).
- **Task inclusion used this model's results.** A task enters only if models rank consistently across seeds, computed with "Universal Brain Model included" (p. 30).

What is missing is what the quoted sentence asks for: a held-out test set and a run by someone else. [More choices](#one-recipe-and-one-read-out-for-every-rival), and [what counts in its favour](#what-counts-in-the-benchmark-s-favour).

## One recipe and one read-out for every rival
page: 30
quote: checkpoints evaluated during pretraining
tag: Caveat
topic: Evaluation

- **One recipe for all baselines.** On a subset of EEG tasks, the shared hyperparameters cost seven tested models 1.4 points on average, up to 2.6, against each one's best setting (Section B.7.4). The EEG lead is 2.7 and the MEG lead 1.8.
- **Shared read-outs cap some rivals.** MEG-XL reaches 24% with the benchmark's pooling and 70% with its authors' read-out on one dataset (Section C.2).
- **Development feedback.** Lite suites exist to score "checkpoints evaluated during pretraining". That suggests the model's recipe was developed with this benchmark's feedback, which the baselines never had.
- **Pretraining overlap** on 37 of 132 pairs, 17 of them on MEG ([data note](#pretraining-overlaps-37-benchmark-pairs)).

## What counts in the benchmark's favour
page: 30
quote: A task enters a device benchmark only
tag: Context
topic: Evaluation

The code and every task configuration are MIT-licensed, and the score is absolute. The Lite suites were selected with this model left out.

Tasks with exploitable confounds were removed even where rival papers report them, and all of the [interested-party choices](#the-benchmark-and-the-winner-share-authors) are disclosed in the appendix.

## The released weights are not the model in the tables
page: 43
quote: so they are not the runs of this work
tag: Caveat
topic: Release

Three different things carry the name.

| | Size | Steps | Data | Available |
|---|---|---:|---|---|
| Leaderboard model | large, 308M | 396,000 | full 113.1k hours | no |
| Scaling and ablation runs | xtiny to large | 90,000 | full corpus | no |
| Released checkpoints | xtiny to base, 1.6M–85M | 90,000 | "studies cleared for release" | Hugging Face |

So no released checkpoint reproduces a number in the paper:

- The largest released model, **base**, has under a third of the leaderboard model's parameters and under a quarter of its training steps.
- It was trained on a subset of the corpus. The paper does not say how many hours were cleared.

## The weights are non-commercial; the pipeline is open
page: 12
quote: under a non-commercial license
tag: Context
topic: Release

I found no benchmark scores for the released checkpoints in the paper. Figure 4b suggests a full-corpus base sits about a point below large on EEG at equal steps, but that is not the released model.

Licences differ by artifact: code and NeuralBench are **MIT**, weights are **CC BY-NC 4.0**, so non-commercial use only. The abstract is accurate about this ("the weights of smaller versions").

What can be reproduced in principle is the pipeline: the pretraining code and every run configuration are public, the data are public but not redistributed, and [the compute is modest](#about-590-gpu-hours).
