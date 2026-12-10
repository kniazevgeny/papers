Notes for Universal Brain Model (Banville, d'Ascoli, Dahan, Gadonneix, Aristimunha et al., Meta FAIR, 2026).
Format is described at the top of lib.js; run `node tools/check.mjs universal-brain` after editing to check
tags, anchors, and links.

## Five devices, five research communities
page: 1
quote: This technical diversity has led clinical and cognitive neuroscience to a scattered set of practices, datasets and models
tag: Context
topic: Background

The five recording devices fall into two physical families, and the split shows up everywhere in the design.

| Device | What it records | Time | Space | Pretraining hours |
|---|---|---|---|---:|
| **EEG** | voltage at the scalp from synchronized cortical currents | ms | cm, blurred by the skull | 42.3k |
| **MEG** | the magnetic field of the same currents, from a helmet of sensors | ms | sharper than EEG | 1.6k |
| **iEEG** | voltage from electrodes inside the skull of surgical patients (sEEG, ECoG, DBS) | ms | mm or finer, but only where clinicians implanted | 61.1k |
| **fMRI** | blood oxygenation (BOLD) across the whole brain | seconds, lagging the neurons | mm | 6.5k |
| **fNIRS** | the same blood signal, from near-infrared light between a source and a detector on the scalp | seconds | cm, outer cortex only | 1.5k |

EEG, MEG and iEEG are **electrical and fast**; fMRI and fNIRS are **hemodynamic and slow**. Sampling rates run from 1 Hz to 500 Hz, and layouts from a dozen electrodes to 91,000 fMRI grayordinates, with a different montage in nearly every dataset.

That is why earlier foundation models mostly took one device each (LaBraM and REVE on EEG, BrainBERT on iEEG, CortexMAE on fMRI), and why MEG and fNIRS, with little public data, lag behind. The introduction also names an open question this paper answers for its own model: benchmarks had not settled whether pretraining helps at all over task-specific networks ([it does here](#what-each-ingredient-buys)).

## How far the five-modality claim goes
page: 1
quote: the first foundation model to unify five major modalities of human brain recording
tag: Caveat
topic: Claims

Take the two words separately.

**"First."** By the paper's own survey (Appendix C.1), earlier multi-device models cover two or three devices: BrainOmni (EEG, MEG), DIVER-1 (scalp and intracranial EEG), Brain-OF (fMRI, EEG, MEG). None has all five, and fNIRS is new to the set. The claim rests on that survey being complete in a field with dozens of 2026 preprints; I could not check it independently.

**"Unify."** What is shared: one encoder, one objective, one set of hyperparameters. What is not:

- Each device keeps [its own tokenizer](#how-each-device-becomes-1-024-tokens) and a learned device embedding.
- Pretraining "treats each device's recordings separately and no objective asks the representations of two devices recorded at the same time to agree" (Section B.5).
- Joint pretraining beats single-device pretraining by 1.0 point on average, significantly only on MEG and iEEG; fMRI is slightly lower ([ablations](#what-each-ingredient-buys)).
- Feeding two simultaneously recorded devices in one pass beats the better device alone on one of three datasets (Section B.5).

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

Foundation models are adapted four ways: linear probe, attentive probe, LoRA, full finetuning. Full finetuning is the headline. One finding holds regardless of who wins (p. 6): under a linear probe, models often keep less than half of their finetuned score, and the probe ranks them almost independently of finetuning (Kendall $\tau$ of 0.10 on EEG). It is the point made in [the SimCLR note on linear evaluation](simclr/#what-linear-evaluation-measures), now with a masked autoencoder as the case in hand ([MAE's own version of the gap](mae/#frozen-features-are-the-weak-spot)).

The task selection is careful about shortcuts: fMRI tasks whose label can be read from a window's position in the run (94–100% without brain data) are excluded. [Who built and ran it](#the-benchmark-and-the-winner-share-authors) is a separate matter.

## A token is one sensor for half a second
page: 3
quote: Recording windows are cut into space-time patches
tag: Core idea
topic: Tokenization

Is "an embedding as the tokenizer" a real thing? Yes. It is the vision-transformer convention, and it is what happens here.

In language models a tokenizer maps text to **integer IDs** from a fixed vocabulary, and an embedding table turns IDs into vectors. A voltage trace has no vocabulary. So the signal is cut into patches and a small network maps each patch straight to a vector. That vector *is* the token. The paper calls the patch-embedding network the "tokenizer". Nothing on the input side is discrete.

A patch is one **spatial unit** (a channel, a cortical area, a source–detector pair) over a short stretch of time. What makes the scheme device-agnostic is what gets added to it:

$$
\text{token} = \underbrace{f_{\text{device}}(\text{patch})}_{\text{what was recorded}} + \underbrace{\mathrm{Fourier}(x, y, z)}_{\text{where, in MNI space}} + \underbrace{\sin(t)}_{\text{when}} + e_{\text{sensor type}} + e_{\text{device}}
$$

Position lives in the token, in **one head coordinate system for all devices**, and the transformer treats its input as a set. A 19-electrode clinical EEG and a 306-sensor MEG are then just different numbers of points in the same space, and an occipital electrode sits near an fMRI visual area. No montage needs to be fixed in advance.

Two things not to confuse this with:

- The **discrete codes** in this paper are prediction *targets* on the output side ([the quantizer note](#discrete-targets-from-k-means-not-from-a-tokenizer-network)).
- LaBraM, BrainOmni and NeuroRVQ pretrain a separate "neural tokenizer", a [VQ autoencoder](vqvae/#tokens-index-a-learned-table) that emits codes. This model has none (p. 58). [GIVT](givt/#discrete-or-continuous-tokens-where-this-leaves-the-question) sets the discrete and continuous options side by side.

## How each device becomes 1,024 tokens
page: 3
quote: A device-specific tokenizer then embeds each patch as a token
tag: Method
topic: Tokenization

The details are in Section A.4 and Table S5 (pp. 40–42).

| Device | Input after preprocessing | Spatial unit | Patch | Patch to vector |
|---|---|---|---|---|
| EEG, MEG | 0.1–75 Hz, 200 Hz | channel | 0.5 s (100 samples) | 4 convolutions, then linear |
| iEEG | 0.1–200 Hz, 500 Hz | contact | 0.5 s (250 samples) | its own CNN, same design |
| fMRI | 1 Hz on 91k grayordinates | one of 407 regions (360 cortical areas, 47 subcortical) | 2 s of the region's grayordinates | one rank-64 projection per region, then a shared one |
| fNIRS | HbO and HbR, 0.01–0.5 Hz, 5 Hz | source–detector pair | 2 s, both hemoglobin signals | linear |

The budget is the same for every device:

- Electrical: 8 s window, at most 64 channels, 16 patches each: $64 \times 16 = 1{,}024$.
- Hemodynamic: 16 s window, 128 units, 8 patches each: $128 \times 8 = 1{,}024$.

Channels are robustly scaled and clipped. fMRI and fNIRS are read 5 s after the stimulus, to absorb the hemodynamic lag. Short fNIRS pairs (under 1.5 cm) are dropped.

Two asymmetries worth noticing. fMRI needs a projection **per region** because regions hold different numbers of grayordinates, so "a linear projection" hides 407 of them. And the 64-channel cap applies to pretraining only: downstream, the encoder reads every channel of the recording, so it is used on longer, unmasked token sets than it was trained on.

## A masked autoencoder that reads a quarter of the window
page: 3
quote: 75 % of the brain patches of each device are masked at random
tag: Method
topic: Architecture

The recipe is [MAE](mae/#the-encoder-never-sees-a-mask-token) (He et al., 2022) moved from image patches to brain patches. The paper calls the model "a variant of a masked autoencoder".

1. **Mask** 75% of the brain tokens of a window at random.
2. **Encode** only the visible 25% (256 tokens) plus 4 register tokens, with one transformer shared by all devices.
3. **Decode** with a 4-layer transformer, half as wide, that receives the encoded tokens and predicts the targets of the masked ones. It is used in pretraining only.

Because the expensive encoder never sees masked tokens, pretraining is cheap ([see the compute figure](#loss-falls-as-a-power-law-of-model-size)).

The blocks are Llama-style (RMSNorm, SwiGLU) with bidirectional attention. Position enters only through the token embeddings, with no positional scheme inside attention.

| Size | Width | Depth | Encoder parameters |
|---|---:|---:|---:|
| xtiny | 128 | 6 | 1.6M |
| tiny | 192 | 12 | 5.3M |
| small | 384 | 12 | 21M |
| base | 768 | 12 | 85M |
| large | 1024 | 24 | 308M |

The model in every leaderboard is **large**, trained 4.4 times longer than the others (396,000 steps against 90,000). Downstream, the output is one embedding per brain token, pooled by an attentive probe of 4.2M parameters.

Differences from image MAE: the targets are [mostly discrete codes rather than raw values](#discrete-targets-from-k-means-not-from-a-tokenizer-network), and a [second, always-masked stream](#the-supervised-part-predict-what-the-participant-saw-or-heard) carries the stimulus. On images, MAE itself found [normalized pixels as good as tokens](mae/#the-target-is-raw-pixels-and-only-the-hidden-ones).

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

$$
\mathcal L_{\text{brain}} = \frac{\mathrm{CE}(k_1,\dots,k_4)}{\ln K} + \mathrm{MSE}(\log \sigma)
$$

- Dividing by $\ln K$ puts a uniform guess at 1.
- Z-scoring throws amplitude away, so $\log\sigma$ is regressed as a side target to keep it.
- **fMRI** uses no quantizer: the z-scored patch, its mean and $\log\sigma$ are regressed with MSE. **iEEG** does both.

The codebooks are the notable part. They are k-means centroids of the z-scored patches themselves, updated for the first 1,000 steps and then frozen. So a "code" is a nearest prototype waveform, and pretraining has one stage, where LaBraM-style models first train a VQ autoencoder.

The usual argument for codes over regression is that MSE on noisy signals rewards predicting a blurry average. The paper does not test it: the quantized targets, the masking ratio and the patch lengths "were fixed during the development of the recipe and are not ablated" (p. 41).

## The supervised part: predict what the participant saw or heard
page: 4
quote: it also predicts their features, which are always fully masked
tag: Core idea
topic: Objective

The "supervised" half of the training has no class labels in it. The supervision is the stimulus.

When a study showed images, played audio or presented text, frozen pretrained models describe that stimulus:

- **DINOv2-L** for images and video frames
- **w2v-BERT 2.0** for audio
- **Llama-3.2-3B** for text

Their features (each read at two-thirds depth) are concatenated into one token per 50 ms, with zeros where a modality is absent. These tokens share the brain tokens' time embedding.

The key design choice: the stimulus stream is **never visible**. The encoder sees brain tokens only, and the decoder must regress the stimulus features (MSE) at each time step. So the encoder is trained to carry whatever in the brain signal predicts what was on the screen or in the headphones. It is brain decoding used as a pretraining loss, with large vision, speech and language models as the teachers.

Three boundaries:

- Stimuli exist for only **3% of the pretraining hours**. The sampler raises that to about 25% of windows.
- "Behavioral and clinical labels are not pretraining targets" (p. 40). Diagnosis, sleep stage and movement are learned only at finetuning.
- Several benchmark tasks have the same form as this loss, for example [retrieving an image from its predicted DINOv2 embedding](#image-retrieval-and-typed-sentences). Their test stimuli are held out of pretraining, but the task itself has been rehearsed.

The measured gain is +1.6 points on average ([ablations](#what-each-ingredient-buys)).

## Fourth-root sampling flattens a 40-to-1 imbalance
page: 4
quote: Each pool of studies receives shares proportional to the fourth root of their hours
tag: Method
topic: Data

The corpus is 113.1k hours from 526 public studies, and it is lopsided. iEEG has 40 times the hours of fNIRS, from only 4.1k patients, because epilepsy monitoring records for days.

| Device | Hours | Share of hours | Share of training windows |
|---|---:|---:|---:|
| iEEG | 61.1k | 54% | 30% |
| EEG | 42.3k | 37% | 29% |
| fMRI | 6.5k | 5.7% | 17% |
| MEG | 1.6k | 1.4% | 15% |
| fNIRS | 1.5k | 1.3% | 9% |

Each device's studies form two pools, with and without stimuli, and a pool's share of windows goes as $\text{hours}^{1/4}$. A 40-fold gap in hours becomes roughly $40^{1/4} \approx 2.5$-fold. Within a pool, studies are drawn by the square root of their size. The same shares weight each device's loss.

The other side of that choice: an hour of MEG is drawn about 19 times as often as an hour of iEEG. Over the headline run ($396{,}000 \times 1{,}024$ windows), by my arithmetic the MEG data is revisited on the order of 85 times and the iEEG data about 4, each time with a new channel subset and mask.

On leakage: the datasets of 95 of the 132 benchmark pairs are left out of pretraining entirely. For the other 37 only the test and validation recordings are held out, and 17 of those are MEG tasks, out of 24 (Section C.2).

The "38.1k subjects" figure counts subjects per study, so a person in two studies counts twice.

## First on all five leaderboards
page: 5
quote: NeuralBench score (full finetuning; 0=dummy, 100= perfect) of the ten best
tag: Result
topic: Benchmark

| Device | Universal Brain Model | Runner-up | Gap |
|---|---:|---|---:|
| EEG | 46.9 | NeuroRVQ, 44.2 | 2.7 |
| MEG | 38.5 | REVE, 36.7 | 1.8 |
| iEEG | 43.5 | PopT, 32.3 | 11.2 |
| fMRI | 52.9 | CortexMAE-F, 50.5 | 2.4 |
| fNIRS | 36.1 | GeoNIRS, 30.3 | 5.8 |

Three things to read off this.

**The scale.** 100 is a perfect model and the best model on any device sits between 36 and 53. Most of these tasks are far from solved by anyone.

**The gaps.** Two are wide (iEEG, fNIRS) and three are 2 to 3 points. The error bars are over three finetuning seeds of a single pretrained model.

**The runner-up on MEG.** REVE was pretrained on EEG only and, under this protocol, still beats every MEG-pretrained model. That is independent evidence for this paper's central bet, that EEG data transfers to MEG.

By category, the lead is concentrated in decoding what people perceive and do: first on 60% of the Vision, Audition & language, Motor and Executive-function pairs. In the Clinical category it is first only on fNIRS, and behind NeuroRVQ (EEG), handcrafted features (MEG), BrainBERT (iEEG) and BNT (fMRI). [How the headline counts are built](#how-highest-overall-and-top-3-on-73-are-counted) matters for exactly that reason.

## How “highest overall” and “top-3 on 73%” are counted
page: 4
quote: on 6 of the 28 Traits and Clinical pairs
tag: Caveat
topic: Aggregation

**"Highest overall score on every device"** is five separate numbers, one per device benchmark. There is no cross-device score, and the paper says device scores are not comparable. Each is a mean over seven categories of equal weight, so a task's weight depends on how crowded its category is: from 1.4% to 14.3% of a device score (p. 32). On iEEG, the single States task weighs as much as all ten Audition & language tasks together.

The authors test this choice. Under five other aggregation rules the model stays first on every device, with one exception: REVE leads MEG when each task's best model sets the ceiling (Section B.7.3). That is a real robustness check in the model's favour.

**"Top-3 on 73% of task–device pairs"** needs more care:

- The field differs by device: 23 other models on EEG and 10 on fNIRS, before handcrafted pipelines. Top-3 of 11 is a lower bar than top-3 of 24.
- Ranks ignore margins. The authors note elsewhere that models "often perform close to chance level, and the small test splits prevent a reliable ranking" (p. 12).
- The 73% is given only as a total. I found no breakdown by device or category; it has to be recounted from Figures S3–S7.

The first-place counts on this page are more informative. First on 52 of 86 perception, motor and executive pairs, 7 of 18 States pairs, and **6 of 28 Traits and Clinical pairs** (median rank 4). That sums to 65 of 132, or 49%. Figure 1 gives another view: averaged over tasks, the model reaches 81–93% of each task's best score.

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

What this is, precisely:

- **A model-size law at fixed data.** Every size sees the same tokens, so compute varies only through parameter count. No experiment varies the amount of pretraining data. "Scale with human brain activity" in the title, and "could keep improving as the amount of publicly available brain imaging data continues to increase" (p. 12), are extrapolations from the other axis.
- **Five points per fit, one run per size.** The confidence band in Figure 4b has three degrees of freedom.
- The loss axes are not comparable across devices, since each device's loss has [different terms](#discrete-targets-from-k-means-not-from-a-tokenizer-network).

### Compute

The model card (p. 43) puts the headline run at about **590 GPU-hours**: 73 hours on 8 H100s. That is small for a 308M-parameter model, and follows from the encoder reading 256 tokens per window.

For comparison, training the baselines on NeuralBench took about 26,000 GPU-hours (Figure S2b, p. 35). Evaluating this model's competitors cost roughly 40 times more than pretraining it. Compute does not look like the binding constraint on a larger version.

## What each ingredient buys
page: 7
quote: our model scores significantly below its pretrained counterpart on every device
tag: Result
topic: Ablations

Three ablations, all on the **base** model at 90,000 steps with full finetuning (Section B.2).

| Comparison | Mean gain | Significant on |
|---|---:|---|
| Pretrained vs. same architecture from scratch | +10.4 | all five devices |
| With vs. without stimulus targets | +1.6 | MEG (+2.4), fMRI (+1.9) |
| Five devices vs. that device alone | +1.0 | MEG (+2.9), iEEG (+1.4) |

**Pretraining is most of the story.** The pretrained model wins on 112 of 132 pairs. For this model, at least, that answers [the introduction's open question](#five-devices-five-research-communities).

**Stimulus targets help modestly.** A signal present in 3% of the hours buys 1.6 points. fNIRS shows +2.6 without significance, driven by a +28.8 on its two Vision tasks.

**Multi-device training is nearly free, and helps MEG.** The joint model is never significantly worse, and fMRI is 0.3 lower. The authors' explanation for MEG is that it borrows from EEG, which records the same sources.

One detail sharpens that last row. The single-device runs use a fifth of the joint batch, about 205 windows per step. In the joint run MEG gets 15% of 1,024, about 154, and iEEG 30%, about 307. So MEG improved while seeing *fewer* of its own windows, which is real transfer. iEEG improved while seeing about 50% more, and the paper does not separate the two effects.

Each configuration was pretrained once (model card, p. 43). The confidence intervals resample tasks and finetuning seeds, so they do not cover run-to-run variation in pretraining.

## Image retrieval and typed sentences
page: 9
quote: Its top-1 accuracy of 6.6, 5.4 and 15.9 % (1 % by chance)
tag: Result
topic: Decoding

### Images

The model is finetuned to predict the DINOv2 embedding of the image a participant is looking at, and the nearest of 100 test images is retrieved.

| Device | Universal Brain Model | Comparator |
|---|---:|---|
| EEG | 6.6% | NeuroRVQ, 5.2% |
| MEG | 5.4% | Brain-OF, 3.7% |
| fMRI | 15.9% | CortexMAE-F, 13.8% |

Chance is 1%, and all three differences have $p < 0.001$. Keep three things in view:

- This is **retrieval among 100 candidates**, not reconstruction, and the top pick is wrong 84–95% of the time.
- The comparators are other foundation models. None of the dedicated image decoders cited in the paragraph is run, so "outperforms highly specialized architectures" (abstract) is not what Figure 5a shows for images.
- Predicting DINOv2 features from brain activity is [the pretraining objective itself](#the-supervised-part-predict-what-the-participant-saw-or-heard).

### Typed text

"Text decoding" means classifying which of 29 keys a healthy participant pressed, from MEG, at known keystroke times. It is motor decoding, not reading out inner speech.

Median character accuracy is **0.71 against 0.63** for Brain2Qwerty v1, and higher for all 23 participants. The pipeline (Section A.6) matters for reading that number:

- The model's features feed **Brain2Qwerty's own sentence transformer**. The result is a backbone swap inside the specialist's design, which the Discussion presents as the intended use.
- Both systems are then corrected by Llama-3.2-3B with a beam search.
- Brain2Qwerty comes from the same group, retrained here on the same 84 training sentences.

The examples in Figure 5 are "among the model's best".

## Seizure detection against a specialist
page: 9
quote: it detects 75 % of each patient's seizures on average, against 60 % for SeizureTransformer
tag: Result
topic: Clinical

This is the paper's strongest head-to-head with a specialized model. SeizureTransformer won the 2025 Seizure Detection Challenge, and here it is retrained on the same public scalp-EEG corpus with its released code. Both detectors share post-processing and event scoring (SzCORE), and both thresholds are set to one false alarm per hour on a development set.

- **75% vs. 60%** of each patient's seizures detected, over the 34 test patients who had seizures (Wilcoxon $p = 0.03$).
- With thresholds tuned on the test patients instead: 76% vs. 69%, not significant ($p = 0.27$).
- On the 9 test patients absent from the pretraining corpus: 82% vs. 46%, not significant ($p = 0.08$).

Limits, most of which the authors state:

- **One significant comparison, at $p = 0.03$.** The other two point the same way without reaching significance.
- That third bullet implies the remaining test patients' recordings were in the unlabeled pretraining data. The effect is no smaller on the 9 clean patients, which is reassuring, but 9 is few.
- The detection head looks 60 s around each step and is **not causal** (Section A.6). This is retrospective review of a recording, not a bedside alarm.
- One false alarm per hour is 24 a day per patient.
- The model card lists "clinical diagnosis, monitoring or any decision about an individual" as out of scope, and the Discussion calls these evaluations retrospective.

On the benchmark's Clinical category as a whole the model does [not lead on EEG](#first-on-all-five-leaderboards). This result is one finetuned task with a purpose-built head.

## The benchmark and the winner share authors
page: 12
quote: blind, privately held test sets will also be vital to limit overfitting to the benchmark
tag: Caveat
topic: Evaluation

The benchmark's lead author is the model's lead author, four of the five device benchmarks first appear in this paper, and all 60 baselines were run by this team. None of that implies a thumb on the scale. It does mean specific choices were made by an interested party:

- **The rules changed alongside the model.** NeuralBench-EEG v2.0 replaces the aggregate (mean rank became a normalized score), the headline adaptation, and six primary datasets, and drops three diagnosis tasks (Table S3, p. 36). Its scores cannot be compared with v1.0.
- **Task inclusion used this model's results.** A task enters only if models rank consistently across seeds, computed with "Universal Brain Model included" (p. 30).
- **One recipe for all baselines.** On a subset of EEG tasks, the shared hyperparameters cost seven tested models 1.4 points on average, up to 2.6, against each one's best setting (Section B.7.4). The EEG lead is 2.7 and the MEG lead 1.8.
- **Shared read-outs cap some rivals.** MEG-XL reaches 24% with the benchmark's pooling and 70% with its authors' read-out on one dataset (Section C.2).
- **Development feedback.** Lite suites exist to score "checkpoints evaluated during pretraining". That suggests the model's recipe was developed with this benchmark's feedback, which the baselines never had.
- **Pretraining overlap** on 37 of 132 pairs, 17 of them on MEG ([data note](#fourth-root-sampling-flattens-a-40-to-1-imbalance)).

What counts in its favour: the code and every task configuration are MIT-licensed, the score is absolute, the Lite suites were selected with this model left out, tasks with exploitable confounds were removed even where rival papers report them, and all of the above is disclosed in the appendix.

What is missing is what the quoted sentence asks for: a held-out test set and a run by someone else.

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
- I found no benchmark scores for the released checkpoints in the paper. Figure 4b suggests a full-corpus base sits about a point below large on EEG at equal steps, but that is not the released model.

Licences differ by artifact: code and NeuralBench are **MIT**, weights are **CC BY-NC 4.0**, so non-commercial use only. The abstract is accurate about this ("the weights of smaller versions").

What can be reproduced in principle is the pipeline: the pretraining code and every run configuration are public, the data are public but not redistributed, and [the compute is modest](#loss-falls-as-a-power-law-of-model-size).
