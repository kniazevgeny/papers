# Clip for the DAS beamforming notes. Re-render with: python anim-src/render.py das-beamforming
# One made-up point scatterer under a 16-element array, in arbitrary units with c = 1. The transmit is
# an untilted plane wave, so its travel time z_s is the same for every element and only the echo's way
# back (eq. 3's d_RX) is drawn. Each echo is a single mark, not a recorded waveform.
import numpy as np
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, GREEN = "#e0b000", "#3fae4f"  # Core idea, Result
FONT = "Helvetica Neue"

ARRAY_Y, MID = 2.5, -3.2  # the array's depth (z = 0) and center, in the medium panel
ELEMS = MID + 0.28 * (np.arange(16) - 7.5)  # element positions x_i
SCAT = np.array([-2.55, -0.5, 0])  # x_s, and z_s = ARRAY_Y - (-0.5) = 3
D_RX = np.hypot(ELEMS - SCAT[0], ARRAY_Y - SCAT[1])  # scatterer back to each element
SHIFT, T0, STRETCH = 6.4, 1.6, 2.2  # data panel: element i drawn at x_i + SHIFT, its echo at T0 - STRETCH * (d_RX - z_s)


def text(s, size=32, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def echo_y(d):
    return T0 - STRETCH * (d - D_RX.min())


class Hyperbola(Scene):
    def construct(self):
        elems = VGroup(*[Rectangle(width=0.2, height=0.14, stroke_width=0).set_fill(INK, 1).move_to([x, ARRAY_Y, 0]) for x in ELEMS])
        scat = Dot(SCAT, radius=0.13, color=AMBER)
        traces = VGroup(*[Line([x + SHIFT, T0 + 0.3, 0], [x + SHIFT, echo_y(D_RX.max()) - 0.4, 0], color=LINE, stroke_width=2) for x in ELEMS])
        heads = VGroup(text("medium", 30, MUTED).move_to([MID, 3.3, 0]), text("echo at each element", 30, MUTED).move_to([MID + SHIFT, 3.3, 0]),
                       text("time →", 28, MUTED).rotate(-PI / 2).next_to(traces, LEFT, 0.2))
        caption = [text("a point scatterer under the array").move_to([0, -3.3, 0])]
        self.add(elems, scat, traces, heads, caption[0])
        self.wait(0.6)

        def say(s):  # cross-fade, so one caption's letters never morph into the next one's
            old, caption[0] = caption[0], text(s).move_to(caption[0])
            return AnimationGroup(FadeOut(old), FadeIn(caption[0]))

        # The echo spreads from the scatterer; each element records it when the wave reaches it.
        r = ValueTracker(0)
        wave = always_redraw(lambda: Arc(max(r.get_value(), 0.01), 0, PI, arc_center=SCAT, color=AMBER, stroke_width=3))  # the half heading back up
        marks = [Rectangle(width=0.22, height=0.1, stroke_width=0).set_fill(AMBER, 1).move_to([x + SHIFT, echo_y(d), 0]) for x, d in zip(ELEMS, D_RX)]
        shown = VGroup()

        def record(m):
            for mark, d in zip(marks, D_RX):
                if r.get_value() >= d and mark not in m:
                    m.add(mark)
        shown.add_updater(record)
        self.add(wave, shown)
        self.play(say("its echo reaches each element at a different time"), r.animate.set_value(D_RX.max() + 0.05), rate_func=linear, run_time=1.8)
        shown.clear_updaters()
        self.remove(wave)
        curve = DashedVMobject(ParametricFunction(lambda x: [x + SHIFT, echo_y(np.hypot(x - SCAT[0], ARRAY_Y - SCAT[1])), 0],
                                                  t_range=[ELEMS[0], ELEMS[-1]], color=AMBER, stroke_width=3), num_dashes=30)
        self.play(say("the marks trace a hyperbola"), Create(curve), run_time=0.7)
        self.wait(0.4)

        self.play(say("delay each trace: the echoes line up"), FadeOut(curve), *[m.animate.set_y(T0) for m in marks], run_time=0.9)
        self.wait(0.3)
        pixel = Square(0.5, color=GREEN, stroke_width=6).set_fill(AMBER, 0.5).move_to(SCAT)
        self.play(say("sum: they add up at the scatterer's pixel"), *[m.animate.move_to(SCAT).scale(0.4) for m in marks], FadeIn(pixel), run_time=0.9)
        self.remove(shown)
        self.wait(1.4)
        # Back to the first frame, so the loop has no jump.
        self.play(say("a point scatterer under the array"), FadeOut(pixel), run_time=0.6)
