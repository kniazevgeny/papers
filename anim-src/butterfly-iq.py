# Clips for the Butterfly iQ notes. Re-render with: python anim-src/render.py butterfly-iq
# CmutDrum uses the textbook lumped model of a CMUT (a spring-held parallel-plate capacitor), in units where the
# collapse voltage is 1; the paper gives no bias value. SoftwareLens is a drawing with c = 1 per unit of time.
# ChannelFunnel is a diagram of one receive group of eight; its numbers are the paper's.
import numpy as np
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, GREEN, INDIGO, ROSE = "#e0b000", "#22a39f", "#3fae4f", "#5b66f1", "#e15c75"  # Core idea, Method, Result, Context, Caveat
FONT = "Helvetica Neue"


def text(s, size=32, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def captioner(scene, first, y=-3.3):
    """Adds a caption line; the returned say(s) cross-fades it, so one caption's letters never morph into the next one's."""
    caption = [text(first).move_to([0, y, 0])]
    scene.add(caption[0])

    def say(s):
        old, caption[0] = caption[0], text(s).move_to([0, y, 0])
        return AnimationGroup(FadeOut(old), FadeIn(caption[0]))
    return say


def deflection(v):
    """Static deflection u (fraction of the gap) under voltage v (fraction of the collapse voltage), or None past collapse.
    Spring k u g balances the plate force eps A V^2 / 2 (g - u g)^2, which in these units is u (1 - u)^2 = 4/27 v^2."""
    roots = np.roots([1, -2, 1, -4 / 27 * v * v])
    real = np.sort(roots[np.abs(roots.imag) < 1e-6].real)
    real = real[(real >= 0) & (real <= 1 / 3 + 1e-9)]
    return real[0] if len(real) else None


# Collapse: u (1 - u)^2 peaks at u = 1/3 with value 4/27, so past v = 1 there is no balance and the membrane snaps down.
assert deflection(0.999) > 0.3 and deflection(1.01) is None


class CmutDrum(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    The textbook lumped model, not a simulation of this device: the membrane is a spring holding one plate of a
    parallel-plate capacitor. Voltages are in units of the collapse voltage, since the paper gives no bias value,
    and the pull is drawn as V², the force at a fixed gap. The same AC, 0.3, is applied alone and then on a 0.6
    bias. Alone it pulls at twice the drive frequency, and its swing in V² is 8 times smaller than on the bias,
    where the middle term 2·V_bias·v dominates. The drawing is not to scale (the real membrane is 25 times thicker
    than the gap) and its deflection is doubled. The membrane simply follows the force; a real one has its own
    dynamics, heavily damped by the tissue in front of it. In this model the force wins once the membrane is pulled
    a third of the way across the gap, which happens at the collapse voltage. It is drawn releasing once the voltage
    falls well below that.
    """
    def construct(self):
        f, ac, bias = 1.25, 0.3, 0.6  # drive frequency (per clip second), AC and DC voltages, in units of the collapse voltage
        cues = [0.6, 2.9, 5.0, 6.1, 7.0]  # AC alone, bias added, ramp to collapse, ramp down, at rest
        tt = np.arange(0, cues[-1] + 0.6, 1 / 600)

        def volts(t):
            if t < cues[0]:
                return 0.0
            if t < cues[1]:
                return ac * np.sin(2 * PI * f * (t - cues[0]))
            dc = bias * min(1, (t - cues[1]) / 0.4) if t < cues[2] else bias + 0.5 * min(1, (t - cues[2]) / 0.7)
            amp = ac if t < cues[2] else ac * max(0, 1 - (t - cues[2]) / 0.3)
            if t >= cues[3]:
                dc, amp = (bias + 0.5) * max(0, 1 - (t - cues[3]) / 0.7), 0
            return dc + amp * np.sin(2 * PI * f * (t - cues[0]))

        V = np.array([volts(t) for t in tt])
        U, down = np.zeros_like(V), False
        for i, v in enumerate(V):
            u = deflection(abs(v))
            down = (u is None) or (down and abs(v) > 0.5)  # once down it stays down until the voltage drops well below collapse
            U[i] = 1.0 if down else u
        assert U.max() == 1.0 and U[-1] == 0

        # AC alone pulls at twice the drive frequency; with the bias the pull follows the drive.
        def strongest(sig):
            spec = np.abs(np.fft.rfft(sig - sig.mean()))
            return np.fft.rfftfreq(len(sig), 1 / 600)[spec.argmax()]
        a, b = (tt > cues[0]) & (tt < cues[1]), (tt > cues[1] + 0.5) & (tt < cues[2])
        assert abs(strongest(V[a] ** 2) - 2 * f) < 0.2 and abs(strongest(V[b] ** 2) - f) < 0.2
        # The same AC pulls (2 V_bias / v) = 4 times harder on the bias: the middle term of V^2 against the last one.
        swing = lambda sig: sig.max() - sig.min()
        assert swing(V[b] ** 2) > 7 * swing(V[a] ** 2)

        # The drum, side view, not to scale: posts, a membrane, the gap and the bottom electrode.
        L, G, cx, base = 4.4, 1.3, -3.2, -0.6  # membrane span, drawn gap, center, top of the bottom electrode
        clock = ValueTracker(0)
        now = lambda: np.interp(clock.get_value(), tt, U)
        mem_y = base + G

        def membrane():
            u = now()
            x = np.linspace(-L / 2, L / 2, 80)
            shape = (1 - (2 * x / L) ** 2) ** 2
            w = G * np.minimum(1, 2 * u * shape) if u < 1 else G * np.minimum(1, 2.2 * shape)  # deflection drawn x2
            return VMobject(color=ROSE if u >= 1 else INDIGO, stroke_width=9).set_points_smoothly([[cx + a, mem_y - d, 0] for a, d in zip(x, w)])

        def waves():  # sound above the membrane: each line carries the membrane's speed from a moment ago
            out = VGroup()
            speed = np.gradient(U, tt)
            for k in range(7):
                when = clock.get_value() - 0.12 * (k + 1)
                p = np.interp(when, tt, speed) if when > 0 and np.interp(when, tt, U) < 1 else 0
                out.add(Line([cx - L / 2 + 0.3, mem_y + 0.4 + 0.26 * k, 0], [cx + L / 2 - 0.3, mem_y + 0.4 + 0.26 * k, 0],
                             color=AMBER, stroke_width=5, stroke_opacity=float(np.clip(abs(p) / 0.8, 0, 1))))
            return out

        posts = VGroup(*[Rectangle(width=0.25, height=G, stroke_width=0).set_fill(LINE, 1).move_to([cx + s * (L / 2 + 0.125), base + G / 2, 0]) for s in (-1, 1)])
        bottom = Rectangle(width=L + 0.5, height=0.3, stroke_width=0).set_fill(INK, 1).move_to([cx, base - 0.15, 0])
        labels = VGroup(text("membrane, 5 µm", 26, INDIGO).move_to([cx, mem_y + 2.55, 0]),
                        text("vacuum gap, 200 nm", 26, MUTED).move_to([cx, base + 0.45, 0]).add_updater(lambda m: m.set_opacity(0 if now() >= 1 else 1)),
                        text("bottom electrode", 26, MUTED).move_to([cx, base - 0.6, 0]))

        # Traces: the voltage, and the pull it makes (∝ V² at a fixed gap), scrolling.
        span, x0, x1 = 3.2, 0.7, 5.6
        def trace(fn, y0, k, color):
            t1 = clock.get_value()
            ts = np.linspace(max(0, t1 - span), t1, 160)
            if t1 <= 0.01:
                return VMobject()
            return VMobject(color=color, stroke_width=4).set_points_as_corners([[x1 - (t1 - s) / span * (x1 - x0), y0 + k * fn(s), 0] for s in ts])
        vy, py = 1.6, -1.6
        coll = VGroup(DashedLine([x0, vy + 1.0, 0], [x1, vy + 1.0, 0], color=ROSE, stroke_width=3), text("collapse", 24, ROSE).move_to([x1 - 0.55, vy + 1.25, 0]))
        axes = VGroup(Line([x0, vy, 0], [x1, vy, 0], color=LINE, stroke_width=2), Line([x0, py, 0], [x1, py, 0], color=LINE, stroke_width=2),
                      text("voltage", 28, MUTED).move_to([x0 + 0.8, vy + 1.75, 0]), text("pull ∝ V²", 28, MUTED).move_to([x0 + 0.85, py + 1.7, 0]))
        traces = [always_redraw(lambda: trace(lambda s: np.interp(s, tt, V), vy, 1.0, TEAL)),
                  always_redraw(lambda: trace(lambda s: np.interp(s, tt, V) ** 2, py, 1.2, AMBER))]
        self.add(posts, bottom, labels, axes, coll, always_redraw(waves), always_redraw(membrane), *traces)
        say = captioner(self, "a CMUT: a membrane over a vacuum gap", y=-3.4)

        def run(t, cap=None):
            if cap:
                self.play(say(cap), clock.animate.set_value(clock.get_value() + 0.3), rate_func=linear, run_time=0.3)
            self.play(clock.animate.set_value(t), rate_func=linear, run_time=t - clock.get_value())

        run(cues[0])
        run(cues[1], "AC alone: a weak pull, at twice the frequency")
        run(cues[2], "on a DC bias, the same AC pulls hard, in step")
        run(cues[3], "too much voltage: the membrane collapses")
        run(cues[4] + 0.2, "a CMUT: a membrane over a vacuum gap")
        for m in traces:
            m.clear_updaters()
        self.play(*[FadeOut(m) for m in traces], run_time=0.3)  # the first frame has no history yet


class SoftwareLens(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A drawing in arbitrary units: 16 elements of one row. Each element fires once, at the delay shown by its bar,
    and sends out a circular wavelet (grey). The blue front is where the wavelets add up. Focus: the outer elements
    fire first, so every path reaches the green point at the same time. Steer: the same rule for a point off to the
    side. Diverge: the middle fires first, as if the wave came from a virtual source behind the array, the transmit
    transcranial ULM uses. On the chip the delays come in 6.25 ns steps and are set along the 64-element direction
    too, which is the "virtual acoustic lens".
    """
    def construct(self):
        top, c, n = 2.0, 4.0, 16  # array height, sound speed (units per clip second), elements drawn
        ex = np.linspace(-4.5, 4.5, n)
        fine = np.linspace(-4.5, 4.5, 90)  # the front is drawn from these, so it is smooth
        plans = [("focus", np.array([0.0, -1.6])), ("focus", np.array([1.6, -1.2])), ("diverge", np.array([0.0, top + 3.0]))]

        def delays(kind, p, x):
            d = np.hypot(x - p[0], top - p[1])
            return (d.max() - d) / c if kind == "focus" else (d - d.min()) / c  # far first to focus; near first to diverge

        # Every ray reaches the focus at the same time; a diverging wave looks like it came from the virtual source.
        for kind, p in plans:
            tau, d = delays(kind, p, ex), np.hypot(ex - p[0], top - p[1])
            assert np.allclose(tau + d / c, (tau + d / c)[0]) if kind == "focus" else np.allclose(tau - d / c, (tau - d / c)[0])

        plan, clock = [0], ValueTracker(0)

        def front():
            kind, p = plans[plan[0]]
            t = clock.get_value()
            tau = delays(kind, p, fine)
            e = np.c_[fine, np.full_like(fine, top)]
            ray = (p - e) if kind == "focus" else (e - p)
            ray /= np.linalg.norm(ray, axis=1, keepdims=True)
            q = e + np.clip(c * (t - tau), 0, None)[:, None] * ray
            fired = t > tau
            pts = [[*a, 0] for a, f in zip(q, fired) if f and a[1] > -2.75]
            return VMobject(color=INDIGO, stroke_width=6).set_points_smoothly(pts) if len(pts) > 3 else VMobject()

        def wavelets():
            kind, p = plans[plan[0]]
            t, tau = clock.get_value(), delays(kind, p, ex)
            return VGroup(*[Arc(c * (t - s), PI, PI, arc_center=[x, top, 0], color=MUTED, stroke_width=1.5, stroke_opacity=0.5)
                            for x, s in zip(ex, tau) if 0.02 < c * (t - s) < top + 2.75])

        most = max(delays(k, p, ex).max() for k, p in plans)

        def bars(i):  # bar height is the delay, the longest one 0.9 units
            tau = delays(*plans[i], ex)
            return VGroup(*[Rectangle(width=0.32, height=max(0.9 * s / most, 0.03), stroke_width=0).set_fill(TEAL, 1)
                            .move_to([x, top + 0.3 + 0.45 * s / most, 0]) for x, s in zip(ex, tau)])

        elems = VGroup(*[Rectangle(width=0.36, height=0.16, stroke_width=0).set_fill(INK, 1).move_to([x, top, 0]) for x in ex])
        shown = bars(0)
        target = Dot([*plans[0][1], 0], radius=0.12, color=GREEN)
        self.add(always_redraw(wavelets), always_redraw(front), elems, shown, target,
                 text("delay per element", 28, MUTED).move_to([-3.2, 3.5, 0]))
        say = captioner(self, "fire the outer elements first: the wave converges", y=-3.4)
        lines = ["fire the outer elements first: the wave converges", "shift the delays: the focus moves, no lens moves",
                 "fire the middle first: a diverging wave"]
        for i, (kind, p) in enumerate(plans):
            # a focused wave arrives at d_max / c, every ray together; a diverging one is followed off the bottom
            arrive = np.hypot(ex - p[0], top - p[1]).max() / c + 0.15 if kind == "focus" else delays(kind, p, ex).max() + (top + 2.75) / c
            self.play(clock.animate.set_value(arrive), rate_func=linear, run_time=arrive)
            self.wait(0.3)
            nxt = (i + 1) % len(plans)
            new_target = Dot([*plans[nxt][1], 0], radius=0.12, color=GREEN) if plans[nxt][0] == "focus" else VMobject()
            clock.set_value(0)
            plan[0] = nxt
            self.play(Transform(shown, bars(nxt)), Transform(target, new_target), say(lines[nxt]), run_time=0.5)


class ChannelFunnel(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A diagram of one receive group, not a circuit. Each of the eight elements has its own amplifier (TIA), and the
    group shares one 10-bit ADC: the chip either averages up to eight TIA outputs in analog or passes one of them
    (page 4). With 1,120 groups, 8,960 elements become 1,120 digitized channels at up to 40 MHz, 448 Gbps in all
    (page 5). The 8,960 amplifiers are the per-element TIAs; the abstract's "more than 11,000" counts other
    amplifiers too. The paper gives no data rate for the USB link.
    """
    def construct(self):
        elements, adcs, rate, bits = 140 * 64, 1120, 40e6, 10
        assert elements == 8960 and elements // 8 == adcs and adcs * rate * bits == 448e9
        ys = 2.0 - 0.46 * np.arange(8)
        xe, xa, xc, xd = -5.2, -3.6, -2.2, -0.85  # elements, amplifiers, combiner, ADC
        cy = ys.mean()
        elems = VGroup(*[Square(0.3, stroke_width=0).set_fill(INK, 1).move_to([xe, y, 0]) for y in ys])
        amps = VGroup(*[Triangle(stroke_width=0).set_fill(TEAL, 1).scale(0.2).rotate(-PI / 2).move_to([xa, y, 0]) for y in ys])
        wires = VGroup(*[Line([xe + 0.15, y, 0], [xa - 0.2, y, 0], color=LINE, stroke_width=3) for y in ys],
                       *[Line([xa + 0.2, y, 0], [xc - 0.52, cy, 0], color=LINE, stroke_width=3) for y in ys],
                       Line([xc + 0.52, cy, 0], [xd - 0.45, cy, 0], color=LINE, stroke_width=3),
                       Arrow([xd + 0.45, cy, 0], [0.35, cy, 0], buff=0, color=LINE, stroke_width=4, max_tip_length_to_length_ratio=0.2))
        comb = RoundedRectangle(corner_radius=0.1, width=1.05, height=0.9, color=INK, stroke_width=3).move_to([xc, cy, 0])
        mode = text("avg", 26).move_to(comb)
        adc = Rectangle(width=0.9, height=0.9, color=INK, stroke_width=3).set_fill(AMBER, 0.25).move_to([xd, cy, 0])
        heads = VGroup(text("elements", 26, MUTED).move_to([xe, 2.75, 0]), text("amplifiers", 26, MUTED).move_to([xa + 0.3, 2.75, 0]))
        group = text("one group of eight", 28).move_to([(xe + xd) / 2, -1.85, 0])

        stats = [("8,960", "elements"), ("8,960", "amplifiers"), ("1,120", "ADCs"), ("448 Gbps", "raw, from all ADCs"),
                 ("USB", "after on-chip I/Q and sums")]
        rows = VGroup(*[VGroup(text(a, 34, weight=BOLD), text(b, 24)).arrange(RIGHT, buff=0.25, aligned_edge=DOWN) for a, b in stats])
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.38).move_to([0.6, 0.45, 0], aligned_edge=LEFT)
        assert rows.get_right()[0] < 5.85
        rows.set_opacity(0.25)
        self.add(wires, elems, amps, comb, mode, adc, heads, group, rows, text("ADC", 26).move_to(adc))
        say = captioner(self, "every element has its own amplifier", y=-3.4)

        def dots(xy, color=AMBER):
            return VGroup(*[Dot([x, y, 0], radius=0.09, color=color) for x, y in xy])

        def light(i):
            return rows[i].animate.set_opacity(1)

        def flow(pick=None):
            live = range(8) if pick is None else [pick]
            d = dots([(xe, y) for y in ys])
            self.add(d)
            self.play(*[m.animate.move_to([xa, y, 0]) for m, y in zip(d, ys)], run_time=0.5)
            self.play(*[m.animate.move_to([xc, cy, 0]).set_opacity(1 if k in live else 0) for k, m in enumerate(d)], run_time=0.5)
            self.remove(d)
            one = Dot([xc, cy, 0], radius=0.13, color=AMBER)
            self.add(one)
            self.play(one.animate.move_to([xd, cy, 0]), run_time=0.35)
            self.play(one.animate.move_to([0.4, cy, 0]).set_opacity(0), run_time=0.35)
            self.remove(one)

        self.wait(0.4)
        self.play(light(0), light(1), run_time=0.3)
        self.play(say("eight share one ADC: averaged…"), run_time=0.3)
        flow()
        self.play(light(2), say("…or one picked per transmit"), Transform(mode, text("pick 1", 24).move_to(comb)), run_time=0.4)
        flow(pick=2)
        self.play(light(3), say("1,120 × 40 MHz × 10 bit = 448 Gbps"), run_time=0.4)
        self.wait(0.6)
        self.play(light(4), say("so the chip shrinks it before the USB link"), run_time=0.4)
        self.wait(1.3)
        self.play(rows.animate.set_opacity(0.25), Transform(mode, text("avg", 26).move_to(comb)), say("every element has its own amplifier"), run_time=0.5)
