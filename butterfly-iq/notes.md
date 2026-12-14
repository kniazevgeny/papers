Notes for the Butterfly iQ ultrasound-on-chip paper (Rothberg, Ralston et al., PNAS 2021). Format is described
at the top of lib.js; run `node tools/check.mjs butterfly-iq` after editing.

## Why piezo probes come in three kinds and 128 channels
page: 1
quote: Current ultrasound systems are based on piezoelectric transducer technology
tag: Context
topic: Background

A **transducer** turns voltage into pressure and back. In a conventional probe that job is done by a **piezoelectric** ceramic (usually PZT), a crystal that changes thickness when a voltage is applied and produces a voltage when squeezed. The paper's case against it comes in two parts:

- **Wiring.** A slab of ceramic is diced into elements, and each element gets its own shielded cable back to the scanner. Cables are bulky, so a probe ends up with about **128 channels**. A 2D array with thousands of elements cannot be wired that way.
- **Bandwidth.** A piezo element rings at a resonance set by its thickness, so it works well over a limited band. Hence [three probe types](#three-probes-for-three-depths).

## Three probes for three depths
page: 1
quote: a minimum of three different classes of piezoelectric probes
tag: Context
topic: Background

Shallow imaging wants high frequencies (better resolution) and deep imaging wants low ones (less attenuation). A narrowband piezo element can't do both, so hospitals keep three probe types: **linear** (high frequency, superficial), **curvilinear** (low frequency, abdomen) and **sector/phased** (low frequency, a small footprint that fits between ribs, for the heart).

## Silicon on the chip answers both problems
page: 1
quote: integration scheme solves the transducer-to-electronics interconnection problem
tag: Core idea
topic: Background

The paper's answer to [wiring and bandwidth](#why-piezo-probes-come-in-three-kinds-and-128-channels) is to make the transducer out of silicon, on top of the chip that drives it. The 8,960 elements then need no cables at all, and a broadband membrane covers 1–10 MHz.

The [transcranial ULM paper](ulm-transcranial/) is the other end of the spectrum: a conventional 96-element piezo phased array wired to a cart-sized research scanner that records every channel's raw data.

## How a CMUT works: a drum over a 200 nm gap
page: 2
quote: The element pitch, membrane thickness, and gap height are chosen to be 208 μm, 5 μm, and 200 nm
tag: Core idea
topic: Transducer

The paper says "MEMS ultrasonic transducer". Its own Table 1 uses the standard name: a **CMUT**, a capacitive micromachined ultrasonic transducer. (MEMS, microelectromechanical systems, means moving parts made with chip fabrication.)

A CMUT element is a **parallel-plate capacitor with one plate free to move**. Here, a 5 µm doped-silicon membrane sits over a sealed cavity, 200 nm above a fixed bottom electrode.

**Transmit.** A voltage $V$ across the gap $g$ pulls the membrane down with the electrostatic force between the plates:

$$
F = \frac{\varepsilon_0 A V^2}{2 g^2}
$$

That force goes as $V^2$, which is why the membrane needs [a bias](#a-dc-bias-makes-the-pull-linear).

## A DC bias makes the pull linear
page: 3
quote: while the voltage applied to the MEMS top membrane is fixed
tag: Math
topic: Transducer

The [CMUT's force](#how-a-cmut-works-a-drum-over-a-200-nm-gap) depends on $V^2$, so a bare AC signal $v(t) = v_0 \sin \omega t$ would pull at twice the frequency and always in one direction. A large DC **bias voltage** fixes that. With $V = V_{\text{bias}} + v(t)$:

$$
V^2 = V_{\text{bias}}^2 + 2 V_{\text{bias}}\, v(t) + v(t)^2
$$

The first term is a static pull that pre-stresses the membrane. The middle term is the useful one: linear in the signal and scaled up by the bias. When $v \ll V_{\text{bias}}$, the last term is small.

![The textbook lumped model, not a simulation of this device: the membrane is a spring holding one plate of a parallel-plate capacitor. Voltages are in units of the collapse voltage, since the paper gives no bias value, and the pull is drawn as V², the force at a fixed gap. The same AC, 0.3, is applied alone and then on a 0.6 bias. Alone it pulls at twice the drive frequency, and its swing in V² is 8 times smaller than on the bias, where the middle term 2·V_bias·v dominates. The drawing is not to scale (the real membrane is 25 times thicker than the gap) and its deflection is doubled. The membrane simply follows the force; a real one has its own dynamics, heavily damped by the tissue in front of it. In this model the force wins once the membrane is pulled a third of the way across the gap, which happens at the collapse voltage. It is drawn releasing once the voltage falls well below that.](anim/cmut-drum.webm)

On the chip, the membrane gets the fixed $V_{\text{BIAS}}$ and the bottom electrode gets the ±25 V pulses ([the pulser note](#a-push-pull-pulser-behind-every-element)).

## Receive, and why the gap is so small
page: 2
quote: MEMS parameters were selected by combination of static analysis of plate theory
tag: Math
topic: Transducer

**Receive.** An incoming echo moves the membrane, which changes the capacitance $C$. With the bias holding a charge on the plates, that change drives a current $i \approx V_{\text{bias}}\, dC/dt$ into the amplifier.

**Why the gap is so small.** Force grows as $1/g^2$, and a sub-micron gap gives strong coupling at tens of volts. The limit is **collapse**: past a certain voltage the electrostatic pull beats the membrane's spring and it snaps down to the bottom. The paper cites a collapse-voltage model (ref. 25) for picking the dimensions but gives no bias value.

## Broadband, and made by lithography
page: 2
quote: to support a broad ultrasound bandwidth
tag: Core idea
topic: Transducer

A piezo element is a resonator, while a thin [CMUT membrane](#how-a-cmut-works-a-drum-over-a-200-nm-gap) is heavily damped by the water or tissue load, and so is broadband. That is where the 1–10 MHz claim comes from.

And a CMUT is made by lithography and wafer bonding rather than by dicing ceramic, so it can be built directly on a chip ([next note](#bonding-the-transducer-onto-finished-electronics)).

## Bonding the transducer onto finished electronics
page: 2
quote: low-temperature metal bond to maintain the integrity of the CMOS
tag: Method
topic: Integration

The obstacle to building a transducer on a [CMOS chip](#cmos-with-high-voltage-transistors) is heat. Finished CMOS wiring tolerates at most about **450 °C**, but a strong silicon-to-silicon bond, the kind that seals a vacuum cavity, needs more.

The workaround is to split the fabrication:

1. **On a separate wafer, hot.** Etch cavities in an oxide layer, bond a silicon-on-insulator wafer over them to form the membranes, and anneal above 450 °C. Trenches in the bottom wafer isolate each element electrically.
2. **Onto the CMOS wafer, cold.** Bond the finished transducer wafer face-down onto the CMOS wafer with a low-temperature **metal bond**, which also makes the electrical contact for each element.
3. Strip the leftover handle silicon and add interconnects.

## CMOS with high-voltage transistors
page: 2
quote: A 0.13-μm BCD
tag: Context
topic: Integration

**CMOS** (complementary metal–oxide–semiconductor) is the process used for nearly all digital and mixed-signal chips. The chip here is a 0.13 µm **BCD** process (bipolar-CMOS-DMOS), a CMOS variant that adds transistors able to withstand high voltage, which the pulsers need.

## Integration, not the membrane, is the novelty
page: 1
quote: Previous attempts to interconnect electronic control and signal processing
tag: Context
topic: Integration

The result of [the bonding](#bonding-the-transducer-onto-finished-electronics) (Fig. 1B, page 2) is one die in which every one of the 8,960 elements sits directly above its own circuitry.

This, more than the membrane physics, is the paper's claim to novelty: CMUTs had been made for decades, and the introduction says earlier integration attempts fell short of a clinical device.

## Who it is compared against
page: 2
quote: Comparison of this UoC to state-of-the-art ultrasound ASIC designs
tag: Result
topic: Specifications

An **ASIC** is a custom chip for one application. Table 1 sets this chip against seven published ultrasound ASICs. Read across each row for the best of the seven: this chip has 8,960 transmit and receive elements where the others reach at most 256 transmit and 3,072 receive, 1,120 on-chip ADC channels against at most 36, and it is the only one with on-chip signal processing or a frequency range (1–10 MHz) rather than a single value.

The table also shows the alternatives to a CMUT: 2D PZT arrays bonded onto chips, and a **PMUT** (piezoelectric micromachined transducer), a membrane driven by a thin piezo film.

## Research prototypes against a product
page: 1
quote: State-of-the-art ultrasonic application-specific IC (ASIC) designs found in the literature
tag: Caveat
topic: Specifications

On channel count and integration the gap in [Table 1](#who-it-is-compared-against) is large and real. Two things to keep in mind when reading it:

- The comparators are mostly **research prototypes** from conference papers (ISSCC, IUS), built to show one circuit idea. This is a shipping product. A table of features ticked tells you nothing about noise or image quality, and none of those are compared.
- The authors chose the rows. "On-chip DSP" is a column only this chip fills.

## 140 copies of one module
page: 2
quote: A 2- × 32-element ultrasound processing unit (UPU) module is replicated 140 times
tag: Method
topic: Architecture

The array is $140 \times 64$ elements, about 30 × 13 mm. The chip is built by tiling one design:

- **Module:** 2 columns × 32 elements, with the analog circuitry under the elements and the digital processing at the edge of the die (Fig. 1C).
- **Half-module:** one column of 32, its own digital processor, and four analog front ends of **8 elements** each.
- **Interface:** each module has one input port, one output port and a clock. Configuration travels as packets addressed by module number.

Repetition makes 8,960 channels a tractable design problem: the engineering goes into one module, and the array size is a matter of how many copies fit.

The group of eight sets the [receive arithmetic](#11-000-amplifiers-1-120-adcs-the-8-to-1-step).

## Transmit: delays at 6.25 ns, and a lens in software
page: 3
quote: each element can have independent delays at 6.25-ns increments
tag: Method
topic: Transmit

To focus a beam at a point, the array fires the far elements first and the near ones later, so that all wavefronts arrive together. To steer, it tilts that delay pattern. Fire everything at once and you get a plane wave; delay from a point behind the array and you get a diverging wave.

![A drawing in arbitrary units: 16 elements of one row. Each element fires once, at the delay shown by its bar, and sends out a circular wavelet (grey). The blue front is where the wavelets add up. Focus: the outer elements fire first, so every path reaches the green point at the same time. Steer: the same rule for a point off to the side. Diverge: the middle fires first, as if the wave came from a virtual source behind the array, the transmit transcranial ULM uses. On the chip the delays come in 6.25 ns steps and are set along the 64-element direction too, which is the "virtual acoustic lens".](anim/software-lens.webm)

**Per-element delays** come in steps of 6.25 ns, one cycle of the 160 MHz system clock. At 1,540 m/s that is about 10 µm of path, a sixteenth of the shortest wavelength used (154 µm at 10 MHz). The lens is in [a later note](#a-virtual-acoustic-lens).

## 280 waveform generators feed 8,960 elements
page: 3
quote: A delay mesh network provides the serialized link
tag: Method
topic: Transmit

**280 waveform generators** with seven output levels make the pulse shape programmable: short pulses, chirps, coded sequences, "apodized and phased" waveforms.

A "delay mesh" passes each waveform from element to element, adding delay at each step, so 280 generators can drive 8,960 elements.

## A virtual acoustic lens
page: 3
quote: enables any virtual acoustic lens on the UoC probe
tag: Method
topic: Transmit

**Delays in both directions.** A 1D piezo array is focused in the elevation direction (across the array) by a fixed acoustic lens, chosen for one depth. Here the 64-element dimension is electronic too, so the elevation focus is set in software.

The list at the end of the paragraph, "virtual lenses, virtual sources, cylindrical waves, or plane waves", is the transmit side of the [delay-and-sum](das-beamforming/#travel-time-out-and-back) picture. Plane and diverging waves are what high-frame-rate imaging uses, including the four virtual sources of [transcranial ULM](ulm-transcranial/#frame-rate-and-scan-time-are-different-numbers).

## A push-pull pulser behind every element
page: 3
quote: provide a ±25-V swing in voltage potential at the MEMS electrode
tag: Method
topic: Transmit

Each element has its own high-voltage pulser: a pair of transistors, one pulling the bottom electrode up and one pulling it down, swinging it ±25 V while the membrane sits at the fixed bias.

**Seven levels, by feedback.** A comparator watches a scaled-down copy of the electrode voltage and stops charging when it reaches one of seven thresholds from a resistor ladder. A staircase waveform is closer to a sine than a square pulse, and can be pre-shaped for the membrane's response.

A **T/R switch** (transmit/receive, page 4) isolates each element's low-voltage amplifier while its own pulser fires next to it.

## Pulser power: C V² per cycle
page: 3
quote: Since the pulsing duration time is only a fraction of the total receiving time
tag: Math
topic: Transmit

To [the pulser](#a-push-pull-pulser-behind-every-element) an element is a capacitor of about 6 pF (5 pF membrane, under 1 pF of wiring). Charging a capacitor through a transistor costs $C V^2$ per cycle whatever the waveform, which gives the formula on the page:

$$
P_{\text{pulser}} = f\, C_p\, (V_{\text{DDHV}} - V_{\text{NEGHV}})^2
$$

For one element at full 50 V swing, $6\,\text{pF} \times 50^2 \approx 15$ nJ per cycle, or 75 mW while pulsing at 5 MHz. Multiply by 8,960 and the array would draw hundreds of watts. The design survives because pulsing takes under about 1% of the time, the rest being spent listening. The paper asserts the pulser is therefore "not a dominant factor" without breaking the budget down.

## 11,000 amplifiers, 1,120 ADCs: the 8-to-1 step
page: 4
quote: the outputs of one to eight TIAs in the same half-column (1 × 32) can be sum-and-averaged in the analog domain
tag: Caveat
topic: Receive

Follow one echo through the chip:

1. **TIA**, a transimpedance amplifier: turns the CMUT's current into a voltage. One per element, 8,960 in all.
2. **Combine:** up to eight TIAs in a group are averaged in analog, or one is selected.
3. **TGC**, time-gain compensation: gain that rises with time after the pulse, since late echoes come from deep and have been attenuated more. Here a 20 dB range in 0.2 dB steps.
4. **ADC**, the analog-to-digital converter: one 10-bit converter sampling at up to 40 MHz per group of eight, 1,120 in all.

![A diagram of one receive group, not a circuit. Each of the eight elements has its own amplifier (TIA), and the group shares one 10-bit ADC: the chip either averages up to eight TIA outputs in analog or passes one of them (page 4). With 1,120 groups, 8,960 elements become 1,120 digitized channels at up to 40 MHz, 448 Gbps in all (page 5). The 8,960 amplifiers are the per-element TIAs; the abstract's "more than 11,000" counts other amplifiers too. The paper gives no data rate for the USB link.](anim/channel-funnel.webm)

## Every element has an amplifier, one in eight a converter
page: 4
quote: Individually digitally configurable TIAs and averaging amplifiers
tag: Caveat
topic: Receive

The abstract's "more than 11,000 amplifiers" and "more than 1,100 ADCs" describe [this chain](#11-000-amplifiers-1-120-adcs-the-8-to-1-step). The probe cannot record all 8,960 channels independently in one shot. Each group of eight is either summed, which is a fixed partial beamform (useful for averaging noise or merging rows in elevation), or multiplexed, one element per transmit.

This is the usual trade for 2D arrays, and the paper's own "reduce the channel count" says as much. It is not hidden. But "8,960 individually addressable elements" is true for transmit and for amplification, and not for simultaneous digitization.

## From 448 Gbps to a USB cable
page: 5
quote: The 1,120 ADCs on-chip can produce 448 Gbps of digitized ultrasound data
tag: Method
topic: Data reduction

The number checks out: $1{,}120 \times 40\,\text{MHz} \times 10\,\text{bits} = 448$ Gbps. A USB link to a phone carries a small fraction of that, so the chip must discard most of it without losing the image. The steps:

- **I/Q demodulation.** Mix each channel down with a sine and a cosine at the center frequency and low-pass filter, leaving the complex envelope (amplitude and phase, no carrier). It varies slowly, so it can be **decimated**, sampled less often.
- **Column summing.** Add the decimated signals along the elevation direction, a partial beamform, which reduces the channel count again.
- **Beamforming in stages** across the chip, the FPGA (a reprogrammable chip in the probe handle) and the phone, each stage reducing the data before the next.

## Raw channel data is what a handheld gives up
page: 5
quote: employ multistage delay-and-sum
tag: Caveat
topic: Data reduction

Beamforming on I/Q data rather than raw RF is exactly the route the [DAS paper recommends](das-beamforming/#why-beamform-i-q-fewer-samples-in-fewer-pixels-out), for the same reason: it is cheaper and loses nothing needed for B-mode or Doppler.

Compare transcranial ULM, which writes **raw RF from every channel** to disk at several Gb/s and processes it offline ([frame rate vs scan time](ulm-transcranial/#frame-rate-and-scan-time-are-different-numbers)). Research methods that need per-channel raw data, like its aberration correction, are exactly what a data-reducing handheld design gives up, unless the chip's modes expose it.

## One pitch for three probes
page: 5
quote: the 208-μm pitch of the MEMS array provides suitable steering and focusing for low-frequency and broad-bandwidth probe emulation
tag: Caveat
topic: Physics

The **pitch** is the center-to-center spacing of elements. It sets how far a beam can be steered before **grating lobes** appear: ghost copies of the beam, pointing elsewhere, that produce false echoes. The textbook rule is pitch $\le \lambda/2$ for wide steering, and pitch around $\lambda$ for an unsteered linear array.

With $\lambda = c/f$ and the 208 µm pitch:

| frequency | wavelength | pitch / $\lambda$ | suits |
|---:|---:|---:|---|
| 2.5 MHz | 616 µm | 0.34 | sector steering (heart) |
| 3.7 MHz | 416 µm | 0.5 | limit for wide steering |
| 7.5 MHz | 205 µm | 1.0 | linear, little steering |
| 10 MHz | 154 µm | 1.35 | linear, grating lobes if steered |

## Steering low, broadband high
page: 5
quote: response between all the emulated probes corresponds to desired applications
tag: Caveat
topic: Physics

So the sentence on [the pitch](#one-pitch-for-three-probes) is precise: steering at low frequency, broadband at high frequency. The one pitch works because each emulated probe uses the array the way that probe would, not because the array has no compromise. This is my reading of the trade-off. The paper gives no beam patterns at the extremes.

The [DAS paper's f-number](das-beamforming/#how-much-of-the-hyperbola-to-use) is the receive-side version of the same element geometry.

## 200 µm resolution, and what "13 indications" means
page: 5
quote: The image resolution has been measured with a performance of down to 200 μm both axial and laterally via in vitro testing
tag: Caveat
topic: Image quality

**200 µm is the best configuration.** Fig. 3 on the next page gives the rest: about **200 µm** for the linear mode, **550 µm** for curvilinear and **650 µm** for sector. These are water-tank and phantom measurements. Against the [ULM probe](ulm-transcranial/#why-use-2-mhz-through-the-temple), which has 0.82 mm axial resolution at 2 MHz, the comparison is fair only by frequency: through skull you cannot use the linear mode.

**The formula is a lower bound.** $S_r \ge c_0 \tau / 2$ says axial resolution can be no better than half the pulse length in space. It does not compute the lateral resolution, which depends on aperture and focus.

The 13 indications are a [regulatory count](#fda-clearance-is-not-a-quality-ranking).

## FDA clearance is not a quality ranking
page: 6
quote: FDA-cleared for clinical indications of abdominal
tag: Caveat
topic: Image quality

The 13 indications come from a **510(k) clearance**, a US route in which a device is shown "substantially equivalent" to one already on the market, the *predicate*. "More indications than any single probe" counts what one probe is cleared for, not how well it images.

## The image comparison is not in the paper
page: 6
quote: been evaluated by independent board-certified physicians
tag: Caveat
topic: Image quality

The paper says images were compared with predicate devices "by independent board-certified physicians for diagnostic equivalence", with details in the SI. The main text has no reader numbers, no blinding description and no cases where it lost. Fig. 4 shows selected images.

Independent comparisons of handheld probes against cart systems belong in other papers, not this one.

## The AI features come without evaluation
page: 6
quote: Convolutional neural networks consume the sequence of ultrasound images and produce movement instructions in real time
tag: Caveat
topic: AI

Two features, described in a paragraph each:

- **Acquisition assistance.** A CNN reads the live ultrasound and tells the user how to move the probe, shown as arrows over the phone's camera view of the probe (Fig. 5A).
- **Ejection fraction.** EF is the fraction of blood the left ventricle pushes out per beat, a standard heart measure. A ResNet with a [U-Net](unet/)-style decoder finds keypoints or segments the ventricle, and EF is computed from end-systolic and end-diastolic volumes (Fig. 5B).

## No data, no accuracy, a vision
page: 9
quote: There are no data underlying this work.
tag: Caveat
topic: AI

For [the AI features](#the-ai-features-come-without-evaluation) there is **no evaluation in the paper**: no training data description, no accuracy, no agreement with sonographers, no test on novice users. The data availability statement is the sentence quoted here. The "collective intelligence" of the title is the Fig. 5C loop of cloud data improving models, presented as a vision.

These features may well have been validated elsewhere. Here they are product descriptions, and the paper is a hardware paper.

## Company paper, company claims
page: 1
quote: The authors are or have been employees of Butterfly Network Inc. and may own stock.
tag: Caveat
topic: Conflicts

Every author worked for Butterfly, the company paid for the work, and most of refs. 23–43 are Butterfly's own patents. The paper was a PNAS Direct Submission, with an editor assigned.

That does not make the engineering claims doubtful. Channel counts, the bonding process and the circuit descriptions are specific, and they are the kind of thing a competitor could check. It does shape [what is left out](#what-a-company-paper-leaves-out).

## What a company paper leaves out
page: 8
quote: the point at which the probe is automatically powered down
tag: Caveat
topic: Conflicts

- **No head-to-head image quality** against a cart-based system in the main text ([the resolution note](#the-image-comparison-is-not-in-the-paper)).
- **No cost figures**, though low cost is the paper's central motivation ("as ubiquitous as the stethoscope").
- **No limitations section.** The thermal limit is in Methods: the probe shuts down at 43 °C, which happens after about 20 minutes in the highest-power modes. The chip draws up to 3 W, and the whole probe under 5 W.

Read it as an architecture description from the people who built the device. It is a good one: the circuit chain from pulser to USB is unusually complete for a commercial system.
