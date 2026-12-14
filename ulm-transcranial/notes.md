# Transcranial ultrasound localization microscopy

Page references use the HAL PDF, including its cover sheet.

## Localizing a point is not resolving two points
page: 3
quote: object is at the center of the diffraction spot
tag: Core idea
topic: Super-resolution

A [single bubble's echo is a blurry spot](#a-bubble-shows-up-as-the-scanner-s-blur), and that spot is all the scanner shows of it. If it is bright enough and not overlapping another one, you can fit its center much more precisely than the spot is wide. Accumulate many such positions over time and the tracks trace the vessels. That's the PALM/STORM analogy: **separate the emitters in time, then localize each one**. No individual ultrasound frame has microscopic resolution.

![A simulated bubble on the paper’s PSF model and pixel grid; the errors hold for this noise only.](anim/localization.webm)

How the paper does it is in the [next note](#finding-each-bubble-in-a-frame).

## A bubble shows up as the scanner's blur
page: 3
quote: these isolated objects consist in diluted ultrasound contrast agents
tag: Context
topic: Super-resolution

Ultrasound blurs anything smaller than about a wavelength. At the 2 MHz used here that is 0.75 mm in brain, and the lateral blur is worse, 1–5 mm depending on depth ([why 2 MHz](#why-use-2-mhz-through-the-temple)). The contrast agent is a suspension of gas microbubbles, mostly 2–9 µm across (page 11), injected into a vein. Each bubble is far smaller than the blur and echoes strongly, so what the scanner shows is the system's **point spread function** (PSF), the image of a single point. How echoes become that image is [delay-and-sum](das-beamforming/#each-scatterer-draws-a-hyperbola).

## Finding each bubble in a frame
page: 14
quote: using a fast local (5 x 5 pixel neighbourhood) 2nd order polynomial fit
tag: Method
topic: Super-resolution

The paper's version: find the local maxima in each frame, keep those that correlate with the Gaussian PSF model (above 0.6, which rejects speckle), then fit a 2nd-order polynomial to the 5 × 5 pixels around each one and take its peak.

## Why use 2 MHz through the temple?
page: 3
quote: acoustic temporal bone window rarely exceeds 20 mm in diameter
tag: Method
topic: Hardware

The probe has to work through a small acoustic window. Higher frequencies can sharpen the conventional image, but the skull attenuates them more strongly. The 2 MHz transmit choice also depends on the probe bandwidth and how strongly the bubbles scatter. The authors report a conventional axial resolution of about 0.82 mm and lateral resolution of 1–5 mm depending on depth. Those are the starting point for localization, not the resolution of the final map.

## Use the bubble as a guide star for beamforming
page: 13
quote: the remaining relative delays appeared
tag: Method
topic: Delay-and-sum

For a candidate point, delay-and-sum shifts the raw receive channels by their expected travel times, then adds them. If the delays are right, echoes from that point line up and reinforce each other. The skull throws this timing off. A bright isolated bubble gives the authors a point-like echo: after subtracting the expected geometric delays, they estimate the leftover per-element shifts and use them to re-beamform the raw data. The correction is regional because a delay pattern that works for one region of the image may not work elsewhere. This corrects timing, not the signal lost to absorption.

![Simulated bubble; the skull is a made-up phase screen on receive only. Drawing not to scale.](anim/skull-aberration.webm)

## The skull breaks DAS's straight-ray assumption
page: 3
quote: distorts the acoustic wave front
tag: Context
topic: Delay-and-sum

The [guide-star correction](#use-the-bubble-as-a-guide-star-for-beamforming) repairs [DAS's hyperbola](das-beamforming/#each-scatterer-draws-a-hyperbola), whose straight-ray assumption the skull breaks. Bone carries sound at about 3,000 m/s against about 1,500 m/s in brain, so where the bone over an element is thicker, the echo reaches that element early. The [speed-of-sound search in the DAS paper](das-beamforming/#picking-the-speed-of-sound-from-the-data) bends the whole curve with one number. Here each element gets its own time shift, modelled as a thin "phase screen" at the array (page 6).

## One correction per region, and what it buys
page: 6
quote: increases the number of microbubbles detected
tag: Method
topic: Delay-and-sum

In the Methods (page 13) the shifts from many bubbles are averaged within each isoplanatic region, an area where they vary by less than an eighth of a period, and a bubble is kept only if the correction made its echo more coherent. The payoff is in the later steps: more bubbles are detected and tracks break less often, +5% to +13% more bubbles among tracks longer than 10 frames (page 6).

## Frame rate and scan time are different numbers
page: 12
quote: compound frames made of the 4 different virtual sources
tag: Method
topic: Ultrafast acquisition

The reported 800 Hz is the rate of *compounded* frames during acquisition. Each frame combines echoes from four diverging-wave transmissions ([why wide transmits](das-beamforming/#ultrafast-one-wide-transmit-instead-of-one-line-at-a-time)). The acquisition ran in one-second bursts alternating with pauses for writing raw data to disk. Fast frames help connect a bubble's positions into a track; a longer scan helps collect enough tracks to fill in the vascular map.

![A timeline drawn to the paper’s numbers (page 12): 4 pulses per frame, 1 s bursts.](anim/acquisition-timing.webm)

## Fix wavefront distortion and motion separately
page: 6
quote: motion artefacts estimated using phase correlation
tag: Method
topic: Motion correction

Skull aberration changes when the echo reaches each receiver, so it is addressed before beamforming. Probe and brain motion shift the tissue itself between frames or bursts, so the authors estimate displacement from tissue echoes and register the bubble positions. Otherwise a stationary vessel can look wide or doubled simply because the tracks were collected in different coordinate frames.

## A density map and a velocity map answer different questions
page: 7
quote: instantaneous 2D speed vector
tag: Core idea
topic: Flow tracking

Accumulating positions shows where bubbles passed. Each frame's positions are linked to the next frame's into tracks (a particle tracker linking positions up to 1 mm apart, page 14), and the tracks are drawn into a density map.

![Made-up vessels, ideal tracking, and half a second of frames, not the paper’s minutes.](anim/accumulation.webm)

Comparing successive positions along a track gives a velocity vector in the imaging plane: displacement divided by elapsed time. In Fig. 3c, the velocity directions help distinguish two overlapping vessels from a junction, which the density image alone makes ambiguous. The missing out-of-plane component matters: a 2D map is not a full reconstruction of the flow.

## What 25 micrometres actually measures
page: 8
quote: near the edge of the vessel
tag: Caveat
topic: Functional resolution

Read Fig. 2 and Fig. 3 as two different tests. In Fig. 2, the authors distinguish a pair of vessels about **214 µm apart**. The **25 µm** result comes from a steep velocity gradient near one vessel edge: neighboring bins had distinguishable speeds in **diastole only**. At about 62 µm, the differences were significant in both systole and diastole. The headline number is a best-case measurement of a local flow gradient, not a demonstration that the system can separate arbitrary vessels 25 µm apart.

## The aneurysm example shows flow, not prognosis
page: 9
quote: almost null velocity at the center
tag: Result
topic: Clinical examples

In Fig. 4, CTA and MRA show the aneurysm's outline. ULM adds an in-plane velocity field, with a slow center and circulation around it. The second case uses the same idea to distinguish flow directions in collateral vessels. These examples show information the technique can add. The study does not establish that the vortex predicts rupture or that the maps improve treatment decisions.

## Short capture was not live imaging
page: 9
quote: lack of real time processing for positioning the probe
tag: Caveat
topic: Clinical workflow

Some examples used 24 seconds of acquisition, but the final image was reconstructed offline. Probe positioning relied on conventional B-mode and color Doppler. The limited temporal acoustic window, depth-dependent out-of-plane blur, and unknown success rate in a larger cohort are separate bottlenecks: making reconstruction faster would not resolve them on its own.