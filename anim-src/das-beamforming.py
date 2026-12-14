# Clips for the DAS beamforming notes. Re-render with: python anim-src/render.py das-beamforming
# Hyperbola, TravelTime and Aperture are drawings in arbitrary units with c = 1, and FocusedVsPlane is a schematic.
# SpeedOfSound, Compounding and Apodization run a small simulation (below): made-up point scatterers under a 64-element, 5 MHz
# linear array, I/Q echoes computed directly, then beamformed with the paper's Eqs. 2, 3, 6, 10 and 15.
import numpy as np
from scipy.signal.windows import tukey
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, GREEN, INDIGO, ROSE = "#e0b000", "#22a39f", "#3fae4f", "#5b66f1", "#e15c75"  # Core idea, Method, Result, Context, Caveat
FONT = "Helvetica Neue"

ARRAY_Y, MID = 2.5, -3.2  # the array's depth (z = 0) and center, in the medium panel
ELEMS = MID + 0.28 * (np.arange(16) - 7.5)  # element positions x_i
SCAT = np.array([-2.55, -0.5, 0])  # x_s, and z_s = ARRAY_Y - (-0.5) = 3
D_RX = np.hypot(ELEMS - SCAT[0], ARRAY_Y - SCAT[1])  # scatterer back to each element
SHIFT, T0, STRETCH = 6.4, 1.6, 2.2  # data panel: element i drawn at x_i + SHIFT, its echo at T0 - STRETCH * (d_RX - z_s)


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


def echo_y(d):
    return T0 - STRETCH * (d - D_RX.min())


class Hyperbola(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    One made-up point scatterer under a 16-element array. The transmit is an untilted plane wave, so the way down
    takes the same time for every element and the spread in arrival times comes from the way back, √((xᵢ − xₛ)² +
    zₛ²)/c. Each echo is drawn as a single mark; real traces are waveforms, the delayed samples are interpolated,
    and they add in phase. Every element is used: no f-number limit on the aperture.
    """
    def construct(self):
        elems = VGroup(*[Rectangle(width=0.2, height=0.14, stroke_width=0).set_fill(INK, 1).move_to([x, ARRAY_Y, 0]) for x in ELEMS])
        scat = Dot(SCAT, radius=0.13, color=AMBER)
        traces = VGroup(*[Line([x + SHIFT, T0 + 0.3, 0], [x + SHIFT, echo_y(D_RX.max()) - 0.4, 0], color=LINE, stroke_width=2) for x in ELEMS])
        heads = VGroup(text("medium", 30, MUTED).move_to([MID, 3.3, 0]), text("echo at each element", 30, MUTED).move_to([MID + SHIFT, 3.3, 0]),
                       text("time →", 28, MUTED).rotate(-PI / 2).next_to(traces, LEFT, 0.2))
        self.add(elems, scat, traces, heads)
        say = captioner(self, "a point scatterer under the array")
        self.wait(0.6)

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


def directivity(theta, w_lam):
    """Eq. 11: a piston element of width W at wavelength lambda. np.sinc(x) is sin(pi x) / (pi x)."""
    return np.cos(theta) * np.sinc(w_lam * np.sin(theta))


# Eqs. 12-13 for W/lambda = 1, the paper's worked example: D(alpha) = 0.71, f# = 1 / (2 tan alpha).
_th = np.linspace(0, PI / 2, 200001)
ALPHA = _th[np.argmin(np.abs(directivity(_th, 1.0) - 0.71))]
FNUM = 1 / (2 * np.tan(ALPHA))
assert round(FNUM, 1) == 1.2, FNUM  # the paper: "If W/lambda = 1, ... f# = 1.2"


class TravelTime(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    One element and one made-up point scatterer, in arbitrary units with c = 1 and t₀ = 0. The transmit is an
    untilted plane wave, so "out" is just the depth zₛ (Eq. 6 with θ = 0) and "back" is Eq. 3's straight line to the
    element. Only the part of the echo still heading up toward the array is drawn. The recorded pulse is schematic:
    a real trace holds overlapping echoes from every scatterer in the medium.
    """
    def construct(self):
        top, xs, zs, xi = 2.4, -2.4, 2.7, -5.4  # array depth, scatterer (x, z) and the one element we follow, c = 1
        back = np.hypot(xi - xs, zs)
        arrive = zs + back  # Eq. 2 with an untilted plane wave (d_TX = z_s), c = 1 and t0 = 0
        elems = VGroup(*[Rectangle(width=0.26, height=0.16, stroke_width=0).set_fill(INK, 1).move_to([x, top, 0])
                         for x in np.linspace(-5.4, 0.6, 16)])
        assert np.isclose(elems[0].get_x(), xi)
        elems[0].set_fill(TEAL, 1)
        scat = Dot([xs, top - zs, 0], radius=0.14, color=AMBER)
        # The trace: element 0's recording, time running down.
        tx, ttop, k = 4.3, 2.4, 0.62  # its x, where t = 0 sits, and scene units per unit of time
        axis = Arrow([tx, ttop, 0], [tx, ttop - k * arrive - 0.9, 0], buff=0, color=LINE, stroke_width=3, max_tip_length_to_length_ratio=0.05)
        heads = VGroup(text("what it records", 30, MUTED).move_to([tx, 3.35, 0]), text("time", 28, MUTED).next_to(axis, DOWN, 0.1),
                       text("this element", 28, TEAL).next_to(elems[0], UP, 0.2).align_to(elems[0], LEFT))
        self.add(elems, scat, axis, heads)
        say = captioner(self, "the array fires a plane wave down")
        self.wait(0.5)

        t = ValueTracker(0)

        def front():  # the plane wave: the line z = c t, until it leaves the panel
            z = t.get_value()
            return Line([-5.7, top - z, 0], [0.9, top - z, 0], color=INDIGO, stroke_width=4) if 0 < z < 5.3 else VMobject()

        def echo():  # the scatterer's spherical wave, only the part still below the array
            r = t.get_value() - zs
            if r <= 0.01:
                return VMobject()
            a = np.arcsin(min(1, zs / r))
            arc = lambda s, w: Arc(r, s, w, arc_center=scat.get_center(), color=AMBER, stroke_width=4)
            return VGroup(arc(0, a), arc(PI - a, a))

        def recording():  # flat until the echo arrives at element 0, then one pulse
            now = t.get_value()
            u = np.linspace(0, now, max(2, int(now * 60)))
            pulse = 0.42 * np.exp(-((u - arrive) / 0.16) ** 2) * np.sin(2 * PI * (u - arrive) / 0.2)
            return VMobject(color=TEAL, stroke_width=4).set_points_as_corners([[tx + p, ttop - k * s, 0] for s, p in zip(u, pulse)])

        waves, trace = VGroup(always_redraw(front), always_redraw(echo)), always_redraw(recording)
        self.add(waves, trace)
        self.play(t.animate.set_value(zs), rate_func=linear, run_time=1.4)
        out = Line([xs, top, 0], scat.get_center(), color=INDIGO, stroke_width=6)
        self.add(out)
        self.play(say("the scatterer sends an echo back"), t.animate.set_value(arrive), rate_func=linear, run_time=1.8)
        way_back = Line(scat.get_center(), elems[0].get_center(), color=AMBER, stroke_width=6)
        labels = VGroup(text("out", 30, INDIGO).next_to(out, RIGHT, 0.15), text("back", 30, AMBER).move_to(way_back).shift(0.35 * LEFT + 0.3 * DOWN))
        tau = BraceBetweenPoints([tx + 0.55, ttop - k * arrive, 0], [tx + 0.55, ttop, 0], color=INK)
        tau_label = text("τ", 36).next_to(tau, RIGHT, 0.12)
        for m in waves:
            m.clear_updaters()  # freeze them where they are, then fade
        self.play(*[FadeIn(m) for m in (way_back, labels, tau, tau_label)], FadeOut(waves), say("τ = (out + back) / c"),
                  t.animate.set_value(arrive + 0.6), rate_func=linear, run_time=0.8)
        self.wait(2.0)
        # Back to the first frame.
        self.play(*[FadeOut(m) for m in (out, way_back, labels, tau, trace, tau_label)], say("the array fires a plane wave down"), run_time=0.6)


class Aperture(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A pixel moving down under a 32-element array, not to scale. Lit elements are the ones Eq. 15 keeps at f# = 1.2,
    the paper's value for W/λ = 1. The inset is Eq. 11's directivity for W/λ = 1, with the ±α cone where it stays
    above −3 dB (0.71). An element is kept exactly when the pixel lies inside that element's cone, which is how Eq.
    12 turns α into an f-number. At f# = 0 every element is summed. Red marks those that see the pixel from beyond
    α: the paper's point is that their echoes are weaker, so they add more noise than signal. Signal and noise are
    not simulated here.
    """
    def construct(self):
        top, mid, pitch, n = 2.6, -2.4, 0.2, 32
        xs = mid + pitch * (np.arange(n) - (n - 1) / 2)
        elems = VGroup(*[Rectangle(width=0.15, height=0.15, stroke_width=0).set_fill(LINE, 1).move_to([x, top, 0]) for x in xs])
        z, fnum = ValueTracker(0.7), ValueTracker(FNUM)  # pixel depth below the array; f# = 0 means every element
        pixel = always_redraw(lambda: Square(0.24, color=GREEN, stroke_width=5).move_to([mid, top - z.get_value(), 0]))

        def used():
            f = fnum.get_value()
            return np.ones(n, bool) if f == 0 else np.abs(xs - mid) <= z.get_value() / (2 * f)  # Eq. 15

        def light(m):
            steep = np.abs(np.arctan2(xs - mid, z.get_value())) > ALPHA
            for e, u, s in zip(m, used(), steep):
                e.set_fill(LINE if not u else ROSE if s else AMBER, 1)
        elems.add_updater(light)

        def rays():
            p = np.array([mid, top - z.get_value(), 0])
            return VGroup(*[Line(p, [x, top - 0.08, 0], stroke_width=2, color=ROSE if abs(np.arctan2(x - mid, z.get_value())) > ALPHA else AMBER)
                            for x, u in zip(xs, used()) if u])
        count = always_redraw(lambda: text(f"{used().sum()} elements", 30).move_to([mid, -2.6, 0]))
        self.add(always_redraw(rays), elems, pixel, count)

        # Inset: one element's directivity, Eq. 11 with W/lambda = 1, and its -3 dB cone (2 alpha wide).
        ex, ey, R = 4.1, 1.9, 2.4
        lobe = ParametricFunction(lambda a: [ex + R * directivity(a, 1) * np.sin(a), ey - R * directivity(a, 1) * np.cos(a), 0],
                                  t_range=[-PI / 2, PI / 2], color=INK, stroke_width=4)
        cone = VGroup(*[DashedLine([ex, ey, 0], [ex + R * np.sin(s * ALPHA), ey - R * np.cos(s * ALPHA), 0], color=AMBER, stroke_width=4) for s in (-1, 1)])
        inset = VGroup(lobe, cone, Rectangle(width=0.3, height=0.18, stroke_width=0).set_fill(INK, 1).move_to([ex, ey + 0.09, 0]),
                       text("one element hears", 28, MUTED).move_to([ex, 3.3, 0]), text("best straight ahead", 28, MUTED).move_to([ex, 2.85, 0]),
                       text("−3 dB", 28, AMBER).move_to([ex + 1.25, ey - 2.15, 0]))
        self.add(inset)
        say = captioner(self, f"f# = {FNUM:.1f}: shallow, few elements see it head-on")
        self.wait(0.8)
        self.play(z.animate.set_value(4.4), say("deeper, the aperture widens: z / f#"), run_time=2.0)
        self.wait(0.4)
        self.play(z.animate.set_value(0.7), run_time=1.0)
        fnum.set_value(0)
        self.play(say("f# = 0: steep angles add mostly noise"), run_time=0.5)
        self.wait(1.4)
        fnum.set_value(FNUM)
        self.play(say(f"f# = {FNUM:.1f}: shallow, few elements see it head-on"), run_time=0.5)


class SparseMatrix(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A toy F: 6 elements with 10 samples each, 8 pixels, f# = 1, c = 1 and an untilted plane wave. Row k holds pixel
    k's two linear-interpolation weights (shade) for each element in its aperture, at the sample where that pixel's
    echo would arrive. Shallow pixels use fewer elements. This F is real, as for RF data; for I/Q it is complex
    because each weight also carries its phase rotator. The 99.8% is the paper's bound for 1,000 samples per element
    and linear interpolation (Eq. 19).
    """
    def construct(self):
        # A toy: 6 elements, 10 samples each, 8 pixels, f# = 1, c = 1 and one sample per unit of time.
        x_el, n_s, t0 = np.arange(6) - 2.5, 10, 3
        pix = [(x, z) for x in (-1, 1) for z in (2, 3, 4, 5)]  # pixel k, depth running fastest
        F = np.zeros((len(pix), len(x_el) * n_s))
        for k, (x, z) in enumerate(pix):
            for i, xi in enumerate(x_el):
                if abs(x - xi) <= z / 2:  # Eq. 15 with f# = 1
                    t = z + np.hypot(xi - x, z) - t0  # Eq. 2, untilted plane wave
                    j, f = int(t), t % 1
                    F[k, i * n_s + j], F[k, i * n_s + j + 1] = 1 - f, f  # linear interpolation, q = 2
        assert (np.count_nonzero(F, 1) <= 2 * len(x_el)).all()
        assert np.count_nonzero(F) == 60, np.count_nonzero(F)

        cw, rh, left, top = 0.12, 0.36, -2.6, 1.0  # cell width and height, matrix corner
        cell = lambda k, j: [left + (j + 0.5) * cw, top - (k + 0.5) * rh, 0]
        frame = Rectangle(width=F.shape[1] * cw, height=len(pix) * rh, color=INK, stroke_width=2).move_to([left + F.shape[1] * cw / 2, top - len(pix) * rh / 2, 0])
        seps = VGroup(*[Line(cell(0, i * n_s - 0.5) + np.array([0, rh / 2, 0]), cell(len(pix) - 1, i * n_s - 0.5) - np.array([0, rh / 2, 0]), color=LINE, stroke_width=2)
                        for i in range(1, len(x_el))])
        cells = VGroup(*[Rectangle(width=cw * 0.8, height=rh * 0.8, stroke_width=0).set_fill(TEAL, max(F[k, j], 0.15)).move_to(cell(k, j))
                         for k, j in zip(*np.nonzero(F))])  # shade = interpolation weight
        blocks = VGroup(*[text(str(i + 1), 26, MUTED).move_to(cell(0, i * n_s + n_s / 2 - 0.5) + np.array([0, 0.45, 0])) for i in range(len(x_el))])
        grid = VGroup(*[Square(0.5, color=INK, stroke_width=2).move_to([-5.0 + 0.6 * (x > 0), top - rh / 2 - 0.65 * (z - 2), 0]) for x, z in pix])
        self.add(text("image = F × data", 38, weight=BOLD).move_to([0, 3.3, 0]),
                 text("one row per pixel, one column per recorded sample", 28, MUTED).move_to([0, 2.65, 0]),
                 text("pixels", 28, MUTED).next_to(grid, UP, 0.25), text("element", 26, MUTED).next_to(blocks, LEFT, 0.3),
                 frame, seps, cells, blocks, grid,
                 text(f"nonzero here: {np.count_nonzero(F)} of {F.size}", 30).move_to([0, -2.65, 0]),
                 text("real sizes (1,000 samples per element): at least 99.8% zeros", 30, MUTED).move_to([0, -3.35, 0]))
        row = SurroundingRectangle(frame, buff=0.04, color=GREEN, stroke_width=5).stretch_to_fit_height(rh).move_to([frame.get_x(), cell(0, 0)[1], 0])
        mark = grid[0].copy().set_fill(GREEN, 0.6).set_stroke(GREEN, 5)
        self.add(row, mark)
        self.wait(0.8)
        for k in [*range(1, len(pix)), 0]:
            self.play(row.animate.set_y(cell(k, 0)[1]), mark.animate.move_to(grid[k]), run_time=0.35)
            self.wait(0.35)


# ---- The simulation behind the last three clips (SI units) ----
F_C, C_TRUE, PITCH, N_EL = 5e6, 1540.0, 0.3e-3, 64  # a PICMUS-like 5 MHz linear array, cut to 64 elements
X_EL = PITCH * (np.arange(N_EL) - (N_EL - 1) / 2)  # Eq. 1
L = (N_EL - 1) * PITCH
W_LAM = 0.27e-3 * F_C / C_TRUE  # element width in wavelengths, for the echo amplitudes
FS, N_T, PULSE = 4 * F_C, 1200, 0.15e-6  # I/Q sampling rate, samples per element, Gaussian envelope width
T_AX = np.arange(N_T) / FS


def d_tx(x, z, theta):
    """Eq. 6: transmit distance of a plane wave tilted by theta."""
    return (np.sign(theta) * L / 2 - x) * np.sin(theta) + z * np.cos(theta)


def iq_data(scats, theta=0.0, noise=0.0):
    """I/Q per element: the RF echo g(t - tau) cos(2 pi f_c (t - tau)) mixed down by exp(-2 pi i f_c t) and low-passed."""
    iq = np.zeros((N_EL, N_T), complex)
    for xs, zs in scats:
        tau = (d_tx(xs, zs, theta) + np.hypot(X_EL - xs, zs)) / C_TRUE  # Eqs. 2-3, t0 = 0
        amp = directivity(np.arctan2(X_EL - xs, zs), W_LAM)
        iq += amp[:, None] * np.exp(-((T_AX - tau[:, None]) / PULSE) ** 2 / 2) * np.exp(-2j * PI * F_C * tau[:, None])
    rng = np.random.default_rng(0)
    return iq + noise * (rng.standard_normal(iq.shape) + 1j * rng.standard_normal(iq.shape))


def das_terms(iq, px, pz, theta=0.0, c=C_TRUE, fnum=0.0, w=1.0):
    """The terms of Eq. 15 for each pixel (rows) and element (columns): linear interpolation, phase rotator, f# mask."""
    tau = (d_tx(px, pz, theta)[:, None] + np.hypot(X_EL - px[:, None], pz[:, None])) / c
    k = np.clip(tau * FS, 0, N_T - 2)
    i0, f = k.astype(int), k % 1
    s = (iq[np.arange(N_EL), i0] * (1 - f) + iq[np.arange(N_EL), i0 + 1] * f) * np.exp(2j * PI * F_C * tau)
    mask = np.abs(px[:, None] - X_EL) <= pz[:, None] / (2 * fnum) if fnum else np.ones(s.shape, bool)
    return s * mask * w, mask


def das(iq, px, pz, **kw):
    return das_terms(iq, px.ravel(), pz.ravel(), **kw)[0].sum(1).reshape(px.shape)


def gray(env, dr=40):
    """B-mode look: log-compress the envelope to dr dB, white on black, as RGBA."""
    g = np.clip(1 + 20 * np.log10(np.abs(env) / np.abs(env).max() + 1e-12) / dr, 0, 1)
    return np.dstack([(255 * g).astype(np.uint8)] * 3 + [np.full(g.shape, 255, np.uint8)])


def picture(rgba, size, center):
    img = ImageMobject(rgba).set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
    return img.stretch_to_fit_width(size).stretch_to_fit_height(size).move_to(center)


class SpeedOfSound(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Simulated: one point scatterer 20 mm deep under a 64-element 5 MHz linear array, true c = 1,540 m/s, one
    untilted plane wave, f# = 1.2. Left: RF echoes of 12 of the elements, each read around the delay DAS computes
    with the assumed c. The dots mark the echo peaks, which line up only at the right c. Right: the beamformed point
    at 40 dB dynamic range, in a 4 × 4 mm window that follows it, since a wrong c also moves it in depth. Bottom:
    Eq. 16 over a grid of pixels around the point, in dB below its peak (floored at −30), with a little noise added
    so the phase variance never reaches zero. One clean point is the easy case. The paper applies the metric to a
    speckle phantom and to carotids.
    """
    def construct(self):
        zs = 20e-3
        iq = iq_data([(0.0, zs)], noise=0.02)  # the noise keeps the phase variance from reaching zero
        cs = np.arange(1400, 1701, 5.0)
        # Eq. 16 over a grid of points around the scatterer, for every candidate c.
        gx, gz = (g.ravel() for g in np.meshgrid(np.linspace(-2e-3, 2e-3, 21), np.linspace(17e-3, 23.5e-3, 33)))
        q = []
        for c in cs:
            s, m = das_terms(iq, gx, gz, c=c, fnum=FNUM)
            q.append(sum(abs(r[k].sum()) ** 2 / np.var(np.unwrap(np.angle(r[k]))) for r, k in zip(s, m) if k.sum() > 1))
        q_db = np.maximum(10 * np.log10(np.array(q) / max(q)), -30)
        assert cs[np.argmax(q)] == C_TRUE, cs[np.argmax(q)]
        # The image at each c, in a 4 x 4 mm window centered where the point lands: depth is computed as c t / 2.
        u = np.linspace(-2e-3, 2e-3, 81)
        frames = [gray(das(iq, *np.meshgrid(u, zs * c / C_TRUE + u), c=c, fnum=FNUM)) for c in cs]

        c = ValueTracker(C_TRUE)
        at = lambda: int(round((c.get_value() - cs[0]) / 5))
        img = picture(frames[at()], 3.2, [3.2, 1.1, 0])
        img.add_updater(lambda m: setattr(m, "pixel_array", frames[at()]))

        # Delayed echoes: element i's RF trace read around tau_i(pixel) for the assumed c, time running down. The dot
        # marks each echo's peak; at the right c every peak sits where DAS reads (the gray line).
        shown = np.round(np.linspace(4, 59, 12)).astype(int)  # inside the f# aperture at this depth
        assert (np.abs(X_EL[shown]) <= zs / (2 * FNUM)).all()
        lx = lambda i: -5.2 + 4.4 * (i - shown[0]) / (shown[-1] - shown[0])
        ty, k = 1.1, 2.6e6  # where DAS reads (y), and scene units per second
        t = np.linspace(-0.45e-6, 0.45e-6, 110)

        def traces():
            cc = c.get_value()
            z_app = zs * cc / C_TRUE  # where the point's image lands, on axis
            err = (z_app + np.hypot(X_EL, z_app)) / cc - (zs + np.hypot(X_EL, zs)) / C_TRUE  # read time minus true arrival
            out = VGroup()
            for i in shown:
                v = t + err[i]
                wig = 0.17 * np.exp(-((v / PULSE) ** 2) / 2) * np.cos(2 * PI * F_C * v)
                out.add(VMobject(color=TEAL, stroke_width=3).set_points_smoothly([[lx(i) + w, ty - k * s, 0] for s, w in zip(t, wig)]),
                        Dot([lx(i) + 0.17, ty + k * err[i], 0], radius=0.08, color=AMBER))
            return out

        # Q_p against c, in dB below its peak.
        px = lambda cc: -5.2 + 9.6 * (cc - cs[0]) / (cs[-1] - cs[0])
        py = lambda d: -3.3 + 1.6 * (d + 30) / 30
        curve = VMobject(color=INK, stroke_width=4).set_points_as_corners([[px(a), py(b), 0] for a, b in zip(cs, q_db)])
        ticks = VGroup(*[text(s, 26, MUTED).move_to([px(v), -3.7, 0]) for v, s in ((1400, "1,400"), (1540, "1,540 (true)"), (1700, "1,700 m/s"))])
        marker = always_redraw(lambda: Dot([px(c.get_value()), py(np.interp(c.get_value(), cs, q_db)), 0], radius=0.12, color=AMBER))
        self.add(text("echoes, delayed with c", 28, MUTED).move_to([-3.0, 3.3, 0]), text("the point's image", 28, MUTED).move_to([3.2, 3.3, 0]),
                 VGroup(text("phase coherence Q", 28, MUTED), text("p", 21, MUTED)).arrange(RIGHT, buff=0.02, aligned_edge=DOWN).move_to([-2.6, -1.25, 0]),
                 DashedLine([-5.5, ty, 0], [-0.5, ty, 0], color=MUTED, stroke_width=2), curve, ticks, img, always_redraw(traces), marker)
        self.add(always_redraw(lambda: text(f"c = {int(round(c.get_value())):,} m/s", 34, weight=BOLD).move_to([3.2, -1.25, 0])))
        self.wait(1.0)
        self.play(c.animate.set_value(1400), run_time=1.5)
        self.wait(0.3)
        self.play(c.animate.set_value(1700), run_time=2.6)
        self.wait(0.3)
        self.play(c.animate.set_value(C_TRUE), run_time=1.3)
        self.wait(0.6)


class Compounding(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Simulated: three made-up point scatterers under a 64-element 5 MHz linear array, and 5 plane waves tilted from
    −10° to +10°, the paper's carotid protocol. Each transmit is beamformed with its own d_TX (Eq. 6) at f# = 1.2.
    The sum adds the complex I/Q images before the envelope is taken. Every panel is shown at 40 dB, normalized to
    its own peak. Isolated points show the sidelobes cancelling. The contrast gain the paper measures (Fig. 8) is in
    a speckle phantom with cysts, which is not simulated here.
    """
    def construct(self):
        scats = [(-3.5e-3, 15e-3), (2.5e-3, 19e-3), (-0.5e-3, 23.5e-3)]
        angles = np.radians([-10, -5, 0, 5, 10])  # the paper's carotid protocol: 5 plane waves from -10 to 10 degrees
        side, z_top = 14e-3, 12e-3  # the imaged square: x from -7 to 7 mm, z from 12 to 26 mm
        px, pz = np.meshgrid(np.linspace(-side / 2, side / 2, 141), np.linspace(z_top, z_top + side, 141))
        bf = [das(iq_data(scats, a), px, pz, theta=a, fnum=FNUM) for a in angles]
        size, lc, rc = 4.6, np.array([-3.0, 0.4, 0]), np.array([3.0, 0.4, 0])
        one = [picture(gray(b), size, lc) for b in bf]
        summed = [picture(gray(s), size, rc) for s in np.cumsum(bf, axis=0)]  # coherent: complex I/Q added, then the envelope
        n = len(angles)
        deg = lambda k: f"{np.degrees(angles[k]):+.0f}°".replace("-", "−").replace("+0", "0")
        under = lambda s, c: text(s, 30).move_to(c + np.array([0, -size / 2 - 0.4, 0]))
        labels = [under(deg(n - 1), lc), under(f"{n} summed", rc)]
        self.add(*[Square(size, stroke_width=0).set_fill("#000000", 1).move_to(c) for c in (lc, rc)],
                 text("one tilted plane wave", 30, MUTED).move_to([lc[0], 3.3, 0]), text("sum so far", 30, MUTED).move_to([rc[0], 3.3, 0]),
                 one[-1], summed[-1], *labels)
        say = captioner(self, "each transmit alone: blurry, with sidelobes", y=-3.45)
        self.wait(0.8)
        self.play(FadeOut(one[-1]), FadeOut(summed[-1]), *[FadeOut(m) for m in labels], run_time=0.4)

        def front(k, d):  # Eq. 6's wavefront d_TX = d, drawn over the left panel
            x = np.linspace(-side / 2, side / 2, 200)
            z = (d - (np.sign(angles[k]) * L / 2 - x) * np.sin(angles[k])) / np.cos(angles[k])
            ok = (z >= z_top) & (z <= z_top + side)
            if ok.sum() < 2:
                return VMobject()
            to = lambda x, z: lc + np.array([x / side * size, size / 2 - (z - z_top) / side * size, 0])
            return Line(to(x[ok][0], z[ok][0]), to(x[ok][-1], z[ok][-1]), color=INDIGO, stroke_width=7)

        for k in range(n):
            corners = [d_tx(x, z, angles[k]) for x in (-side / 2, side / 2) for z in (z_top, z_top + side)]
            d = ValueTracker(min(corners))
            wave = always_redraw(lambda: front(k, d.get_value()))
            labels = [under(deg(k), lc), under(f"{k + 1} summed", rc)]
            self.play(FadeIn(labels[0]), *([FadeOut(prev[0]), FadeOut(one[k - 1])] if k else []), run_time=0.2)
            self.add(wave)
            anims = [say("summed: sidelobes cancel, the points sharpen")] if k == 1 else []
            self.play(d.animate.set_value(max(corners)), *anims, rate_func=linear, run_time=0.5)
            self.remove(wave)
            self.play(FadeIn(one[k]), run_time=0.2)
            self.play(FadeIn(summed[k]), FadeIn(labels[1]), *([FadeOut(summed[k - 1]), FadeOut(prev[1])] if k else []), run_time=0.3)
            prev = labels
        self.play(say("each transmit alone: blurry, with sidelobes"), run_time=0.4)
        self.wait(0.9)


def lobes(db):
    """Peak sidelobe (dB) and -6 dB main-lobe width (samples) of a beam profile peaking at its center."""
    c = int(np.argmax(db))
    r = c
    while r + 1 < len(db) and db[r + 1] < db[r]:
        r += 1
    l = c
    while l > 0 and db[l - 1] < db[l]:
        l -= 1
    return max(db[:l].max(), db[r + 1:].max()), np.count_nonzero(db >= -6)


class Apodization(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Simulated: one point 20 mm deep under a 64-element 5 MHz linear array, one untilted plane wave, every element
    used. The weights morph from rectangular to Hann (a Tukey window, taper 0 to 1). The curve is the beamformed
    amplitude along a horizontal line through the point, in dB, with the rectangular profile kept in grey. The
    numbers are for this simulated broadband pulse, with main-lobe width measured at −6 dB. A continuous wave would
    give the textbook −13 dB first sidelobe for a rectangular aperture. The tapered windows are this note's
    addition, not something the paper tests.
    """
    def construct(self):
        zs, half = 20e-3, 3e-3
        iq = iq_data([(0.0, zs)])
        lat = np.linspace(-half, half, 241)
        mm = 2 * half * 1e3 / (len(lat) - 1)

        def profile(r):  # lateral cut through the point at its depth, every element used (f# = 0)
            env = np.abs(das(iq, lat, np.full_like(lat, zs), w=tukey(N_EL, r)))
            return np.maximum(20 * np.log10(env / env.max()), -50)
        (psl_r, w_r), (psl_h, w_h) = lobes(profile(0)), lobes(profile(1))
        assert -20 < psl_r < -15 and psl_h < -35 and w_h > 1.4 * w_r, (psl_r, psl_h, w_r, w_h)

        r = ValueTracker(0)  # Tukey taper: 0 is rectangular, 1 is Hann
        bx = lambda i: -5 + 10 * i / (N_EL - 1)
        bars = always_redraw(lambda: VGroup(*[Rectangle(width=0.1, height=max(1.5 * w, 0.005), stroke_width=0).set_fill(AMBER, 1)
                                              .move_to([bx(i), 1.2 + 0.75 * w, 0]) for i, w in enumerate(tukey(N_EL, r.get_value()))]))
        to = lambda x, d: [5 * x / half, 0.1 - 2.6 * d / -50, 0]
        curve = lambda db, color: VMobject(color=color, stroke_width=4).set_points_as_corners([to(x, d) for x, d in zip(lat, db)])
        beam = always_redraw(lambda: curve(profile(r.get_value()), TEAL))
        axes = VGroup(Line(to(-half, -50), to(half, -50), color=LINE, stroke_width=2), Line(to(0, 0), to(0, -50), color=LINE, stroke_width=2),
                      text("0 dB", 26, MUTED).next_to(to(-half, 0), LEFT, 0.15), text("−50", 26, MUTED).next_to(to(-half, -50), LEFT, 0.15),
                      text("−3 mm", 26, MUTED).next_to(to(-half, -50), DOWN, 0.15).shift(0.4 * RIGHT), text("3 mm", 26, MUTED).next_to(to(half, -50), DOWN, 0.15))
        self.add(text("weights across the 64 elements", 28, MUTED).move_to([0, 3.35, 0]), bars, axes, curve(profile(0), LINE), beam,
                 text("beam profile through the point", 28, MUTED).move_to([0, 0.55, 0]))
        stats = lambda name, w, psl: text(f"{name}: main lobe {w * mm:.2f} mm, sidelobes {psl:.0f} dB".replace("-", "−"), 32).move_to([0, -3.45, 0])
        rect, hann = stats("rectangular", w_r, psl_r), stats("Hann", w_h, psl_h)
        self.add(rect)
        self.wait(1.0)
        self.play(r.animate.set_value(1), FadeOut(rect), FadeIn(hann), run_time=1.8)
        self.wait(1.6)
        self.play(r.animate.set_value(0), FadeOut(hann), FadeIn(rect), run_time=1.4)
        self.wait(0.6)


# The ultrafast note's arithmetic: 4 cm deep, each transmit waits for the echo's round trip.
LINES, DEPTH = 128, 0.04
ROUND_TRIP = 2 * DEPTH / C_TRUE
assert round(ROUND_TRIP * 1e6) == 52 and round(1 / ROUND_TRIP, -3) == 19000, ROUND_TRIP
assert round(1 / (LINES * ROUND_TRIP), -1) == 150, 1 / (LINES * ROUND_TRIP)


class FocusedVsPlane(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Schematic, not simulated: four made-up points, a 128-line scan drawn with 32 elements. Both sides take the same
    time per transmit, the echoes' round trip from the bottom of the field. Focused, each transmit images one line;
    a plane wave gives a whole frame. Its points are drawn blurred to stand for the missing transmit focus (the
    compounding clip simulates real single-wave images). Left out: scanners that fire several focused lines at once,
    and the extra transmits both sides spend on compounding or multiple foci.
    """
    def construct(self):
        w, h, top = 4.8, 4.4, 2.35  # each panel: the medium, with the array along its top edge
        lc, rc = -3.0, 3.0
        scats = [(-1.4, 1.1), (0.9, 1.6), (-0.3, 2.7), (1.5, 3.5)]  # x from the panel's center, depth below the array
        line_x = lambda k: lc - w / 2 + (k - 0.5) * w / LINES  # the center of focused line k, 1-based
        n = ValueTracker(1)  # the transmit being fired: focused line n, plane-wave frame n
        d = ValueTracker(0)  # how deep the current pulse is
        done = lambda: int(n.get_value()) - (d.get_value() < h)  # transmits whose echoes are all in

        def array(c):
            return VGroup(*[Rectangle(width=0.1, height=0.12, stroke_width=0).set_fill(INK, 1).move_to([x, top + 0.08, 0])
                            for x in c + 0.15 * (np.arange(32) - 15.5)])

        def tissue(c):  # the scatterers, before anything is imaged
            return VGroup(*[Circle(0.1, color=MUTED, stroke_width=2).move_to([c + x, top - z, 0]) for x, z in scats])

        def left_image():  # the lines imaged so far: a black B-mode strip with crisp white points
            edge = lc - w / 2 + done() * w / LINES
            if done() < 1:
                return VMobject()
            g = VGroup(Rectangle(width=edge - (lc - w / 2), height=h, stroke_width=0).set_fill("#000000", 1)
                       .move_to([(lc - w / 2 + edge) / 2, top - h / 2, 0]))
            return g.add(*[Dot([lc + x, top - z, 0], radius=0.09, color=WHITE) for x, z in scats if lc + x < edge])

        def beam():  # focused line n: narrow at mid-depth, with its pulse at depth d
            x, z = line_x(n.get_value()), d.get_value()
            half = lambda y: 0.06 + 0.6 * abs(y - h / 2) / (h / 2)
            clip = lambda v: np.clip(v, lc - w / 2, lc + w / 2)
            ys = np.linspace(0, h, 21)
            outline = [[clip(x - half(y)), top - y, 0] for y in ys] + [[clip(x + half(y)), top - y, 0] for y in ys[::-1]]
            g = VGroup(Polygon(*outline, stroke_width=0).set_fill(TEAL, 0.35))
            if 0 < z < h:
                g.add(Line([clip(x - half(z)), top - z, 0], [clip(x + half(z)), top - z, 0], color=TEAL, stroke_width=7))
            return g

        def plane():
            z = d.get_value()
            return Line([rc - w / 2, top - z, 0], [rc + w / 2, top - z, 0], color=INDIGO, stroke_width=7) if 0 < z < h else VMobject()

        # One plane wave has no transmit focus, so its image of the same points is blurred.
        blur = VGroup(Rectangle(width=w, height=h, stroke_width=0).set_fill("#000000", 1).move_to([rc, top - h / 2, 0]),
                      *[Dot([rc + x, top - z, 0], radius=0.3, color=WHITE, fill_opacity=0.22) for x, z in scats],
                      *[Dot([rc + x, top - z, 0], radius=0.15, color=WHITE, fill_opacity=0.6) for x, z in scats])
        left = always_redraw(left_image)
        self.add(*[Rectangle(width=w, height=h, color=LINE, stroke_width=2).move_to([c, top - h / 2, 0]) for c in (lc, rc)],
                 tissue(lc), tissue(rc), left, array(lc), array(rc),
                 text("focused, line by line", 30, MUTED).move_to([lc, 3.35, 0]), text("one plane wave", 30, MUTED).move_to([rc, 3.35, 0]),
                 always_redraw(beam), always_redraw(plane),
                 always_redraw(lambda: text(f"lines: {done()} of {LINES}", 30).move_to([lc, -2.55, 0])),
                 always_redraw(lambda: text(f"frames: {done()}", 30).move_to([rc, -2.55, 0])))
        say = captioner(self, "each transmit waits for its echoes")
        self.wait(0.5)

        # The first two transmits, at the same pace on both sides.
        for k in (1, 2):
            n.set_value(k)
            d.set_value(0)
            self.play(d.animate.set_value(h), rate_func=linear, run_time=0.8)
            self.play(*([FadeIn(blur), say("one wave, and DAS forms every pixel")] if k == 1 else [Indicate(blur[1:], color=WHITE, scale_factor=1.1)]), run_time=0.35)
        # The other 126 focused lines, fast: only the beam is drawn, since the pulses would blur together.
        self.play(say(f"fast-forward to {LINES} transmits"), run_time=0.3)
        self.play(n.animate.set_value(LINES + 0.999), rate_func=linear, run_time=2.6)
        n.set_value(LINES)
        self.play(say(f"{LINES} transmits: 1 frame vs {LINES} frames"), run_time=0.4)
        self.wait(1.2)
        # Back to the first frame: fade a still copy of the finished scan while the trackers reset.
        scan = left_image()
        self.add(scan)
        n.set_value(1)
        d.set_value(0)
        self.play(FadeOut(scan), FadeOut(blur), say("each transmit waits for its echoes"), run_time=0.5)
