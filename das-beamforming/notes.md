Notes for "So you think you can DAS?" (Perrot, Polichetti, Varray, Garcia; Ultrasonics 2021). Page numbers
follow the arXiv v3 PDF. Format is described at the top of lib.js; run `node tools/check.mjs das-beamforming` after editing.

## A tutorial on the step every ultrasound image goes through
page: 1
quote: Delay-and-sum (DAS) is the most widespread digital beamformer in high-frame-rate ultrasound imaging
tag: Context
topic: Background

A viewpoint, not a new method. The paper writes delay-and-sum (DAS) down carefully, gives working Matlab code (the appendix) and argues that two settings are often chosen badly: the **receive f-number** and the **speed of sound**. Its complaint is about fairness: new beamformers are benchmarked against DAS, and [a badly tuned DAS flatters them](#a-weak-baseline-flatters-every-new-beamformer). New to ultrasound? Start with [what a probe records](#from-element-echoes-to-a-b-mode-image).

Where it sits in the library:

- [Transcranial ULM](ulm-transcranial/#use-the-bubble-as-a-guide-star-for-beamforming) beamforms with DAS from diverging waves and then corrects the delays the skull distorts. This paper is the uncorrected baseline.
- The [Butterfly probe](butterfly-iq/#from-448-gbps-to-a-usb-cable) runs "multistage delay-and-sum" split between its chip, FPGA and phone.

## From element echoes to a B-mode image
page: 1
quote: Similar to a medical ultrasound transducer, an antenna array is defined as a group of connected individual antennas (or elements)
tag: Context
topic: Background

A probe records no image. A linear probe is a row of small transducers, the **elements** (often 128), that send a pulse at a few MHz and then listen. Each records an **RF trace** over a few tens of microseconds: echoes from everything in front of it, deeper ones later. [Butterfly](butterfly-iq/#why-piezo-probes-come-in-three-kinds-and-128-channels) covers the hardware.

The chain: **transmit** → **record** a trace per element → often demodulate to [I/Q](#i-q-data-and-the-phase-rotator) → **beamform** → **envelope** → **log-compress** into grey levels. Only beamforming mixes elements, turning time into space: DAS reads each trace at the pixel's echo time and adds.

The paper calls nearly any probe a **phased array**, since its delays are set electronically. Clinicians keep that word for small cardiac probes.

## Ultrafast: one wide transmit instead of one line at a time
page: 1
quote: we opted for diverging [12] and plane waves to be in line with the most recent literature
tag: Core idea
topic: Ultrafast imaging

A conventional scanner builds a frame **line by line**: one focused beam per image line, each waiting for echoes from the deepest point. **Ultrafast** imaging fires one wide **plane** or **diverging** wave that lights the whole field, and DAS forms every pixel from that single recording: a camera flash instead of a scanning laser.

![Schematic, not simulated: four made-up points, a 128-line scan drawn with 32 elements. Both sides take the same time per transmit, the echoes' round trip from the bottom of the field. Focused, each transmit images one line; a plane wave gives a whole frame. Its points are drawn blurred to stand for the missing transmit focus (the compounding clip simulates real single-wave images). Left out: scanners that fire several focused lines at once, and the extra transmits both sides spend on compounding or multiple foci.](anim/focused-vs-plane.webm)

At 4 cm deep a round trip takes 52 µs, so at most about 19,000 transmits a second: about 150 frames/s with 128 focused lines, 19,000 with single plane waves.

The price is focus. One unfocused wave gives a blurrier, lower-contrast image, so systems [compound](#coherent-compounding-several-transmits-one-image) several and spend frame rate back. The paper calls "ultrafast" a misnomer and keeps it.

## A weak baseline flatters every new beamformer
page: 2
quote: DAS is most often chosen as the substandard reference method
tag: Core idea
topic: Evaluation

A **beamformer** is any map from element traces to pixels. DAS is the fixed, linear one, [a sparse matrix](#das-is-one-sparse-matrix). **Adaptive** beamformers compute weights from the data at each pixel ([page 9](#apodization-the-weights-the-paper-leaves-at-one)); **learned** ones train a network. Each is reported as beating DAS.

The paper's point is the familiar ML one: an untuned baseline inflates every gain. DAS has hyperparameters, chiefly the receive [f-number](#how-much-of-the-hyperbola-to-use) and the [speed of sound](#picking-the-speed-of-sound-from-the-data), and a careless f-number visibly costs contrast ([page 8](#the-physical-rules-match-the-brute-force-optimum)).

What the paper doesn't do is re-run a published comparison against a tuned DAS. How much of the literature's gains would vanish is argued, not measured.

## Scope: a flat array, one image plane, one speed of sound
page: 2
quote: To make things simpler, we focus on rectilinear arrays
tag: Caveat
topic: Assumptions

The equations cover less than "DAS" suggests:

- **Elements on a straight line.** Linear and phased (cardiac) probes qualify. Convex ones are left out, the paper says because unfocused waves are still rare on them. DAS itself works for any element positions; Eqs. 1 and 3–6 assume this line.
- **One image plane.** One row of elements, 2D images. 3D matrix probes need the same sum with a second lateral coordinate.
- **One uniform speed of sound**, plus the straight-ray, single-scattering model behind [the hyperbola](#each-scatterer-draws-a-hyperbola).

The last is the weak one. Page 1 grants that speed varies and says 1,540 m/s "can occasionally be suboptimal". Fat bends and slows the wave, and [the skull](ulm-transcranial/#use-the-bubble-as-a-guide-star-for-beamforming) needs per-element corrections.

## Travel time out and back
page: 2
quote: Forming an image from sound requires estimating the round-trip traveltimes
tag: Math
topic: Delays

Everything in DAS comes from one number per pixel and element: how long the echo took. Put the array along $z = 0$, element $i$ at $x_i$, a scatterer at $\mathbf{X}_s = (x_s, z_s)$, and assume one speed of sound $c$:

$$
\tau_i(\mathbf{X}_s) = \frac{d_{\text{TX}}(\mathbf{X}_s) + d_{\text{RX}}(\mathbf{X}_s, x_i)}{c} - t_0
$$

![One element and one made-up point scatterer, in arbitrary units with c = 1 and t₀ = 0. The transmit is an untilted plane wave, so "out" is just the depth zₛ (Eq. 6 with θ = 0) and "back" is Eq. 3's straight line to the element. Only the part of the echo still heading up toward the array is drawn. The recorded pulse is schematic: a real trace holds overlapping echoes from every scatterer in the medium.](anim/travel-time.webm)

**Receive** is the same for every transmit: a straight line from scatterer back to element.

$$
d_{\text{RX}} = \sqrt{(x_i - x_s)^2 + z_s^2}
$$

**Transmit**, $d_{\text{TX}}$, depends on [what was fired](#the-transmit-distance-diverging-or-plane-wave). $t_0$ absorbs everything not in the geometry: when recording started, the delay through the probe's lens, the pulse length.

## The transmit distance: diverging or plane wave
page: 3
quote: a plane wave is a limiting case of a circular wave
tag: Math
topic: Delays

Two kinds of transmit are used for fast imaging:

- **Diverging (circular) wave.** The array fires as if from a **virtual source** $(x_0, z_0)$ behind it. For a source behind the middle of the array, $d_{\text{TX}} = \lVert \mathbf{X}_s - \mathbf{X}_0 \rVert - |z_0|$: distance from the virtual source, minus the part travelled before reaching the array.
- **Plane wave** tilted by $\theta$. Push the virtual source to infinity and the expression becomes linear in position (Eq. 6, derived in the appendix): $d_{\text{TX}} = z_s \cos\theta + (\operatorname{sgn}(\theta)\, L/2 - x_s) \sin\theta$. With no tilt it is just $z_s$.

## Transcranial ULM uses the diverging case
page: 3
quote: We define a circular-wave transmit by its tilt
tag: Context
topic: Delays

Transcranial ULM fires [diverging waves](#the-transmit-distance-diverging-or-plane-wave) from four virtual sources 11.44 mm behind a 19.2 mm array, giving an 80° fan suited to a small acoustic window. [The paper's frame-rate note](ulm-transcranial/#frame-rate-and-scan-time-are-different-numbers) is about combining those four.

## Each scatterer draws a hyperbola
page: 3
quote: the presence of a scatterer is indicated by a hyperbolic signature
tag: Core idea
topic: Delays

Stack the element traces side by side, element position across and time down. A single point scatterer shows up as a curve: earliest at the element directly above it, later at elements further away. Since $\tau_i$ grows like $\sqrt{(x_i - x_s)^2 + z_s^2}$, the curve is a **hyperbola** (Eq. 7, Fig. 3).

DAS reads that picture backwards. For pixel $\mathbf{X}_s$, it sums the data along the hyperbola that pixel *would* make:

$$
s_{\text{bf}}(\mathbf{X}_s) = \sum_{i} s_i\big(\tau_i(\mathbf{X}_s)\big)
$$

If a scatterer is really there, the samples line up in phase and add up. If not, they hold unrelated echoes with random phases and mostly cancel. Every pixel is computed independently, which is why DAS parallelizes trivially.

![One made-up point scatterer under a 16-element array. The transmit is an untilted plane wave, so the way down takes the same time for every element and the spread in arrival times comes from the way back, √((xᵢ − xₛ)² + zₛ²)/c. Each echo is drawn as a single mark; real traces are waveforms, the delayed samples are interpolated, and they add in phase. Every element is used: no f-number limit on the aperture.](anim/hyperbola.webm)

## Interpolated samples, and a curve set by the speed of sound
page: 4
quote: must be estimated from the closest discrete values
tag: Method
topic: Delays

Two details of the [hyperbola sum](#each-scatterer-draws-a-hyperbola):

- The samples needed fall between recorded ones, so each is **interpolated**: linear interpolation is the paper's default.
- The speed of sound sets the hyperbola's shape: faster sound gives a flatter curve. Use the wrong $c$ and DAS sums along the wrong curve ([the speed-of-sound note](#picking-the-speed-of-sound-from-the-data)).

## Three assumptions behind the hyperbola
page: 2
quote: linearity, straight-ray propagation, weak backscattering
tag: Caveat
topic: Delays

The model behind [the hyperbola](#each-scatterer-draws-a-hyperbola) has three assumptions: linear propagation, straight rays, and weak scattering (each echo bounces once).

The skull in [transcranial ULM](ulm-transcranial/#use-the-bubble-as-a-guide-star-for-beamforming) breaks the straight-ray one, and the bubble-based correction there fixes the delays per element instead.

## RF and I/Q: two forms of one trace
page: 3
quote: which can be obtained by I/Q demodulation
tag: Context
topic: Signals

A raw trace is **RF** (radio frequency): a carrier at the probe's center frequency $f_c$, a few MHz, whose amplitude carries the echo.

Most systems first convert it to **I/Q**: multiply by $e^{-2\pi i f_c t}$ and low-pass filter. What remains is a complex signal whose magnitude is the echo envelope (what B-mode displays) and whose phase is what Doppler measures. It changes slowly, so it can be sampled far less often.

## I/Q data and the phase rotator
page: 4
quote: Summation and demodulation are non-commutating operators.
tag: Math
topic: Signals

Once the carrier is removed from [I/Q data](#rf-and-i-q-two-forms-of-one-trace), a delay no longer shifts the phase the way it would have. Delaying I/Q by $\tau$ and adding is not the same as delaying RF and then demodulating. To put back the phase the carrier would have accumulated, each term gets a **phase rotator**:

$$
IQ_{\text{bf}}(\mathbf{X}_s) = \sum_{i} IQ_i\big(\tau_i(\mathbf{X}_s)\big)\, e^{2\pi i f_c \tau_i(\mathbf{X}_s)}
$$

Without it, the terms of the sum would be combined with phase errors and cancel where they should add.

## Why beamform I/Q: fewer samples in, fewer pixels out
page: 6
quote: In an extreme situation, it is possible to beamform I/Q onto a single pixel
tag: Method
topic: Signals

RF has to be beamformed on a grid fine enough to detect the envelope afterwards. I/Q can be beamformed straight onto the display grid, even a single pixel. Fewer samples in, fewer pixels out.

The [Butterfly chip](butterfly-iq/#from-448-gbps-to-a-usb-cable) demodulates to I/Q right after its ADCs for the same reason.

## How much of the hyperbola to use
page: 5
quote: it is recommended to use the top part only of the hyperbolas
tag: Math
topic: Aperture

An element hears best straight ahead. Its sensitivity at angle $\vartheta$ from its axis, for an element of width $W$ at wavelength $\lambda$, is

$$
D(\vartheta) = \cos\vartheta \, \operatorname{sinc}\!\left(\frac{\pi W}{\lambda} \sin\vartheta\right)
$$

The far ends of a hyperbola come from elements looking at the pixel from a steep angle; they contribute mostly noise. So DAS restricts the **aperture**, the elements summed for a pixel, to those within an angle $\alpha$ of it. That is the **receive f-number**, depth over aperture width:

$$
f_\# = \frac{z}{\text{aperture}} = \frac{1}{2 \tan\alpha}, \qquad \text{use element } i \text{ only if } |x_s - x_i| \le \frac{z_s}{2 f_\#}
$$

The aperture grows with depth, keeping the viewing angle constant. $f_\# = 0$ means all elements, always.

![A pixel moving down under a 32-element array, not to scale. Lit elements are the ones Eq. 15 keeps at f# = 1.2, the paper's value for W/λ = 1. The inset is Eq. 11's directivity for W/λ = 1, with the ±α cone where it stays above −3 dB (0.71). An element is kept exactly when the pixel lies inside that element's cone, which is how Eq. 12 turns α into an f-number. At f# = 0 every element is summed. Red marks those that see the pixel from beyond α: the paper's point is that their echoes are weaker, so they add more noise than signal. Signal and noise are not simulated here.](anim/aperture.webm)

## The rule: stop where directivity falls to −3 dB
page: 5
quote: a rule-of-thumb compromise is to discard amplitudes below
tag: Method
topic: Aperture

Choose the [aperture angle](#how-much-of-the-hyperbola-to-use) $\alpha$ where directivity falls to −3 dB, $D(\alpha) = 0.71$, using the shortest significant wavelength $\lambda = c/(f_c + B/2)$.

For $W/\lambda = 1$ this gives $f_\# \approx 1.2$, and for their 5 MHz probe ($W/\lambda \approx 1.17$) $f_\# \approx 1.4$.

## The rule shifts with the probe
page: 8
quote: It depends on the transducer (element width, center frequency) and pulse-echo bandwidth
tag: Math
topic: Aperture

The [−3 dB rule](#the-rule-stop-where-directivity-falls-to-3-db) depends on element width in wavelengths. My numbers, from the same equation:

| probe | $W/\lambda$ | $f_\#$ |
|---|---:|---:|
| typical cardiac phased array | 0.5 | 0.7 |
| ULM's XP 5-1 (0.2 mm pitch) at its 2 MHz transmit | ≤ 0.26 | ≈ 0.56 |
| the same probe at its upper band edge, about 4.2 MHz | ≤ 0.55 | ≈ 0.7 |

## At ULM's depths the probe is the aperture
page: 4
quote: the more omnidirectional it becomes
tag: Caveat
topic: Aperture

Small elements are nearly omnidirectional, so phased arrays tolerate a wide aperture ([numbers](#the-rule-shifts-with-the-probe)).

At ULM's depths the rule hardly binds anyway: at 60 mm, an f-number of 0.56–0.7 would ask for an aperture of 86–107 mm, and the probe is 19.2 mm wide. There the probe's size limits the lateral resolution, as [the ULM paper's 1–5 mm figure](ulm-transcranial/#why-use-2-mhz-through-the-temple) reflects. The f-number matters most near the probe.

## Apodization: the weights the paper leaves at one
page: 9
quote: instead of each of the signal samples (inside the receive aperture) contributing equally to the final sum
tag: Method
topic: Aperture

**Apodization** means weighting each element's contribution before summing:

$$
s_{\text{bf}}(\mathbf{X}_s) = \sum_i w_i(\mathbf{X}_s)\, s_i\big(\tau_i(\mathbf{X}_s)\big)
$$

The f-number is the simplest apodization: weight 1 inside the aperture, 0 outside, a rectangular window. The paper's Eq. 15 uses exactly that and never discusses tapered windows, the standard alternative:

- A **rectangular** aperture gives the narrowest main beam but high **sidelobes**, response to things beside the pixel: haze filling dark regions like vessels and cysts.
- A **tapered** window (Hann, Tukey) down-weights the edge elements. Sidelobes drop and contrast improves, at the cost of a slightly wider beam.

![Simulated: one point 20 mm deep under a 64-element 5 MHz linear array, one untilted plane wave, every element used. The weights morph from rectangular to Hann (a Tukey window, taper 0 to 1). The curve is the beamformed amplitude along a horizontal line through the point, in dB, with the rectangular profile kept in grey. The numbers are for this simulated broadband pulse, with main-lobe width measured at −6 dB. A continuous wave would give the textbook −13 dB first sidelobe for a rectangular aperture. The tapered windows are this note's addition, not something the paper tests.](anim/apodization.webm)

## The aperture is a window
page: 9
quote: some data samples contribute more than others do
tag: Context
topic: Aperture

[Apodization](#apodization-the-weights-the-paper-leaves-at-one) is the usual window trade from spectral analysis: the aperture is to the beam pattern what a time window is to a spectrum.

Apodization can be applied on transmit too, which is what the [Butterfly paper](butterfly-iq/#transmit-delays-at-6-25-ns-and-a-lens-in-software) means by "apodized" waveforms.

## Adaptive beamformers compute the weights from the data
page: 9
quote: perform a weighted sum and adjust the weights to the data
tag: Caveat
topic: Aperture

**Adaptive** beamformers, such as minimum variance or coherence-factor weighting, compute the [apodization weights](#apodization-the-weights-the-paper-leaves-at-one) from the data at each pixel.

The paper's view of them is skeptical in three ways: they cost more, they can distort the phase Doppler relies on, and their gains are measured on phantoms with metrics that may not matter clinically. Its practical point stands either way: a comparison against DAS means little unless DAS had a sensible f-number and speed of sound.

## Picking the speed of sound from the data
page: 5
quote: The idea is to determine the speed of sound that returns the hyperbolas with minimal phase dispersion.
tag: Method
topic: Speed of sound

Scanners assume 1,540 m/s, an average for soft tissue. Fat is slower, and phantoms drift with temperature. A wrong $c$ means summing along the wrong hyperbolas.

The test: with the right $c$, the samples along each hyperbola should have nearly the same phase, since they are the same echo. With the wrong $c$ their phases spread. The paper scores a candidate $c$ by

$$
\mathcal{Q}_p(c) = \sum_{k=1}^{M} \frac{\big|IQ_{\text{bf}}(\mathbf{X}_s^{(k)})\big|^2}{\operatorname{Var}(\varphi)_k}, \qquad \hat c = \arg\max_c \mathcal{Q}_p(c)
$$

over $M$ pixels ([how to read it](#brightness-over-phase-spread)).

![Simulated: one point scatterer 20 mm deep under a 64-element 5 MHz linear array, true c = 1,540 m/s, one untilted plane wave, f# = 1.2. Left: RF echoes of 12 of the elements, each read around the delay DAS computes with the assumed c. The dots mark the echo peaks, which line up only at the right c. Right: the beamformed point at 40 dB dynamic range, in a 4 × 4 mm window that follows it, since a wrong c also moves it in depth. Bottom: Eq. 16 over a grid of pixels around the point, in dB below its peak (floored at −30), with a little noise added so the phase variance never reaches zero. One clean point is the easy case. The paper applies the metric to a speckle phantom and to carotids.](anim/speed-of-sound.webm)

## Brightness over phase spread
page: 6
quote: to prioritize the contribution of the bright speckles
tag: Math
topic: Speed of sound

Each term of [$\mathcal{Q}_p$](#picking-the-speed-of-sound-from-the-data) is brightness after beamforming divided by the variance of the unwrapped phase along that pixel's hyperbola.

Yoon et al., whom the paper credits, minimized the phase variance alone. Weighting by intensity lets bright speckle dominate the vote. The Matlab function `ezsos` in the appendix runs a 1D search between 1,200 and 1,700 m/s.

## One speed per scan, not a map
page: 6
quote: we propose to estimate an average speed of sound (i.e. a constant), not a mapping
tag: Caveat
topic: Speed of sound

$\hat c$ is **one constant per scan**, an average. A few hundred pixels and a single transmit suffice. It cannot model a medium where speed varies from place to place, and the paper says so on page 1.

The skull is the extreme case, and [ULM handles it differently](ulm-transcranial/#use-the-bubble-as-a-guide-star-for-beamforming): a separate delay correction for each element, estimated from isolated bubbles, per region.

## DAS is one sparse matrix
page: 6
quote: is large but very sparse since it mostly contains zero-valued elements
tag: Method
topic: Implementation

The sum is linear in the data, so the whole beamformer is a matrix. Stack all I/Q samples from all elements into one vector, $n_s N_e$ long, and

$$
\mathbf{IQ}_{\text{bf}} = \mathbf{F}_{\text{DAS}}\, \mathbf{IQ}
$$

Row $k$ of $\mathbf{F}_{\text{DAS}}$ belongs to pixel $k$. It holds the interpolation weights for the samples on that pixel's hyperbola, times the phase rotators, and zeros outside the f-number aperture. Each row touches at most $q$ samples per element, $q = 2$ for linear interpolation, so with 1,000 samples per element, over 99.8% of the matrix is zero.

![A toy F: 6 elements with 10 samples each, 8 pixels, f# = 1, c = 1 and an untilted plane wave. Row k holds pixel k's two linear-interpolation weights (shade) for each element in its aperture, at the sample where that pixel's echo would arrive. Shallow pixels use fewer elements. This F is real, as for RF data; for I/Q it is complex because each weight also carries its phase rotator. The 99.8% is the paper's bound for 1,000 samples per element and linear interpolation (Eq. 19).](anim/sparse-matrix.webm)

## Build the matrix once, beamform with one product
page: 6
quote: only needs to be calculated once
tag: Method
topic: Implementation

- **Build once, reuse.** As long as the probe, transmit and pixel grid stay the same, the [matrix](#das-is-one-sparse-matrix) is fixed. Beamforming a frame is then one sparse matrix–vector product, fast on a GPU. Several frames with the same transmit are a sparse matrix times a dense matrix.
- **Everything is in the matrix.** Delays, aperture, apodization and speed of sound are all baked in. Changing $c$ means rebuilding it, which is what `ezsos` does inside its search.

## DAS is a fixed linear layer
page: 9
quote: If DAS is the chosen beamformer to train DL systems
tag: Context
topic: Implementation

For ML readers: DAS is a **fixed linear layer** with geometry-derived weights, [one sparse matrix](#das-is-one-sparse-matrix). That is why learned beamformers can start from it, and why, as the discussion notes, a learned beamformer trained to imitate DAS images inherits whatever settings produced them.

## Coherent compounding: several transmits, one image
page: 2
quote: a number of transmissions are necessary to allow the corresponding backscattered signals to be combined
tag: Method
topic: Compounding

One plane wave lights up the whole field at once but focuses nothing on transmit, so the image is blurry and low in contrast. **Coherent compounding** fires several waves at different angles (or from different virtual sources), beamforms each with its own $d_{\text{TX}}$, and sums the complex results **before** taking the envelope:

$$
IQ_{\text{comp}}(\mathbf{X}_s) = \sum_{k=1}^{N_{\text{tx}}} IQ_{\text{bf}}^{(k)}(\mathbf{X}_s)
$$

At each pixel, the echoes from all angles arrive in phase and add. Elsewhere they disagree and cancel: a transmit focus at every pixel, synthesized after the fact. Summing envelopes instead (*incoherent* compounding) only averages speckle; [Butterfly](butterfly-iq/#from-448-gbps-to-a-usb-cable) offers both.

![Simulated: three made-up point scatterers under a 64-element 5 MHz linear array, and 5 plane waves tilted from −10° to +10°, the paper's carotid protocol. Each transmit is beamformed with its own d_TX (Eq. 6) at f# = 1.2. The sum adds the complex I/Q images before the envelope is taken. Every panel is shown at 40 dB, normalized to its own peak. Isolated points show the sidelobes cancelling. The contrast gain the paper measures (Fig. 8) is in a speckle phantom with cysts, which is not simulated here.](anim/compounding.webm)

## Seventy-five transmits buy mostly contrast
page: 7
quote: generated by coherent compounding with the whole dataset
tag: Result
topic: Compounding

The cost of [compounding](#coherent-compounding-several-transmits-one-image) is time: frame rate is the pulse repetition rate divided by $N_{\text{tx}}$.

Fig. 8 shows what that buys: going from one plane wave to the full PICMUS set of 75, from −16° to +16°, raises CNR from about 7 dB to about 12 dB (read off the plots), while lateral resolution improves only from about 0.6 to 0.5 mm.

**CNR** (contrast-to-noise ratio) measures how well a dark cyst stands out from speckle. **FWHM**, full width at half maximum, is how wide a thin wire looks: lateral resolution.

## In vivo, a few angles
page: 7
quote: Five steered plane waves
tag: Context
topic: Compounding

The in vivo carotid scans compromise with 5 angles at over 6 kHz. [Transcranial ULM](ulm-transcranial/#frame-rate-and-scan-time-are-different-numbers) compounds 4 diverging waves, fired at 4,900 Hz, into 800 Hz frames: few enough angles to track moving bubbles, enough to see them.

## The physical rules match the brute-force optimum
page: 8
quote: These values determined using a brute-force search were consistent with those estimated by physical reasoning
tag: Result
topic: Validation

On the PICMUS phantom (a public plane-wave dataset from a 128-element 5 MHz linear array), the two rules predicted:

- **f-number 1.4**, from directivity at −3 dB.
- **Speed of sound 1,570 m/s**, from maximizing $\mathcal{Q}_p$ on a single plane wave.

Sweeping both parameters over a grid, contrast and lateral resolution peaked at $c \approx$ 1,550–1,600 m/s and $f_\# \approx$ 1.1–1.6. Both predictions fall inside. Fig. 9 maps the error relative to the optimum over both parameters at once. For lateral resolution the good region is a narrow band in speed of sound; for contrast it is broader. The cost of skipping the f-number is in the [next note](#full-aperture-fills-the-vessel-with-artifacts).

## Full aperture fills the vessel with artifacts
page: 8
quote: The artefacts related to a full aperture are well visible in the lumen
tag: Result
topic: Validation

Fig. 8 (page 7) shows the cost of $f_\# = 0$ (all elements always): CNR falls and the wire images widen.

The in vivo carotid (Fig. 11) makes the same point visibly, with artifacts filling the vessel lumen at full aperture.

## Good defaults, not derived optima
page: 8
quote: We heuristically found that a -3dB-directivity threshold gives a good compromise
tag: Caveat
topic: Validation

The paper's evidence base for its rules is **one phantom dataset**, one probe, single-plane-wave images, and eight carotid scans with another linear array. The f-number threshold itself was found heuristically.

Treat both rules as good defaults for linear arrays, not as derived optima.

## An "apparent" speed of 1,400 m/s
page: 8
quote: This value may seem abnormally low.
tag: Caveat
topic: Speed of sound

In eight healthy carotids, maximizing $\mathcal{Q}_p$ gave $1{,}510 \pm 41$ m/s. In one subject it gave **1,400 m/s**, below any plausible soft tissue.

The authors' reading is honest: the number "probably does not reflect" the true average speed. It is the constant that makes the image best by their metric, and it may be compensating for things DAS does not model: fat layers, air, aberration. So $\hat c$ is a **focusing parameter**, not a measurement of the tissue. Using it as a diagnostic quantity, as the discussion suggests for fatty liver, would need a separate validation.

## In vivo, the speed of sound changed little
page: 9
quote: mainly for calibration or in vitro comparisons
tag: Caveat
topic: Speed of sound

In vivo the speed-of-sound correction changed the image little, apart from stretching it in depth: depth is computed from time with $c$, so changing $c$ rescales the $z$ axis. The f-number made the visible difference.

Their conclusion, that speed of sound matters "mainly for calibration or in vitro comparisons", is more modest than the abstract.

## A speculation that points at ULM
page: 9
quote: there might nevertheless be some interest in super-resolution localization of microbubbles
tag: Context
topic: Localization

The authors flag this as speculation, and it is the link to [transcranial ULM](ulm-transcranial/). ULM finds each bubble by locating the peak or centroid of its blurry spot, the point spread function (PSF), far more precisely than the spot's width ([localizing is not resolving](ulm-transcranial/#localizing-a-point-is-not-resolving-two-points)). A wrong speed of sound distorts the PSF and shifts where its center lands, so tuning $c$ could make localization more robust.

## Through the skull, one parameter per element
page: 9
quote: Optimizing the speed of sound and thus refining the PSF could make localization more robust
tag: Context
topic: Localization

Through the skull the problem is bigger than one constant. The ULM paper estimates a **per-element delay error** from bubbles and re-beamforms with corrected delays per region.

In the terms used here, it replaces the hyperbola from one global $c$ with a measured one ([guide star](ulm-transcranial/#use-the-bubble-as-a-guide-star-for-beamforming)). The $\mathcal{Q}_p$ idea, phases aligned along the right curve, is the same principle, applied with one parameter instead of 96.
