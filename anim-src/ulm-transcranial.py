# Clips for the transcranial ULM notes. Re-render with: python anim-src/render.py ulm-transcranial
# The probe is the paper's XP 5-1 (96 elements, 0.2 mm pitch) at its 2 MHz transmit, in brain at c = 1,500 m/s.
# Localization and Accumulation draw bubbles with the paper's Gaussian PSF model instead of beamforming them.
# SkullAberration runs a small RF simulation: one bubble, one diverging wave, a skull modelled as the paper's
# near-field phase screen, then the paper's correction (flatten, cross-correlate, shift, beamform again).
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.signal import hilbert
from manim import *

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER, TEAL, GREEN, INDIGO, ROSE = "#e0b000", "#22a39f", "#3fae4f", "#5b66f1", "#e15c75"  # Core idea, Method, Result, Context, Caveat
BONE = "#ece4d2"
FONT = "Helvetica Neue"

C, C_BONE, F0 = 1500.0, 3000.0, 2e6  # brain and bone, "~1500" and "~3000" m/s (page 3); 2 MHz pulses (page 12)
LAM = C / F0
assert round(LAM * 1e6) == 750 and round(LAM / 4 * 1e6) == 188  # the paper's 188 µm bins are "λ/4"
N_EL, PITCH = 96, 0.2e-3
APERTURE = N_EL * PITCH
assert round(APERTURE * 1e3, 1) == 19.2  # "19.2 mm acoustic aperture"
X_EL = PITCH * (np.arange(N_EL) - (N_EL - 1) / 2)
Z_VS = -11.44e-3  # the virtual source behind the middle of the array (the paper uses four, 3.2 mm apart)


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


def gray(env, dr=30, ref=None):
    """B-mode look: log-compress the envelope to dr dB below ref (default: its peak), white on black, as RGBA."""
    g = np.clip(1 + 20 * np.log10(np.abs(env) / (ref or np.abs(env).max()) + 1e-12) / dr, 0, 1)
    return np.dstack([(255 * g).astype(np.uint8)] * 3 + [np.full(g.shape, 255, np.uint8)])


def picture(rgba, w, h, center, how="bilinear"):
    img = ImageMobject(rgba).set_resampling_algorithm(RESAMPLING_ALGORITHMS[how])
    return img.stretch_to_fit_width(w).stretch_to_fit_height(h).move_to(center)


def psf(x, z, at, depth=40e-3):
    """The paper's PSF model (page 14): a Gaussian spot λ deep and arctan(λ/d) wide in angle, here taken as FWHMs."""
    sx, sz = depth * np.arctan(LAM / APERTURE) / 2.355, LAM / 2.355
    return np.exp(-((x - at[0]) / sx) ** 2 / 2 - ((z - at[1]) / sz) ** 2 / 2)


class Localization(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Simulated: one bubble at 40 mm depth, drawn with the paper's PSF model (a Gaussian λ deep and arctan(λ/d) wide
    in angle, d being the 19.2 mm aperture, taken here as full widths at half maximum) plus a little noise. The
    pixels follow the paper's grid, λ/6 deep and 0.5° across, drawn as rectangles. The bubble drifts across two
    pixel edges. The red box is the brightest pixel, which can only jump; the cross is the 5 × 5 polynomial fit. The
    error figures hold for this noise level only: real precision depends on the signal-to-noise ratio (page 3),
    which through a skull is low.
    """
    def construct(self):
        depth = 40e-3
        dx, dz = depth * np.radians(0.5), LAM / 6  # the paper's grid: 0.5° across, λ/6 deep
        nx, nz = 9, 25
        X, Z = np.meshgrid((np.arange(nx) - 4) * dx, (np.arange(nz) - 12) * dz)
        rng = np.random.default_rng(1)
        noise = 0.03 * (rng.standard_normal(X.shape) + 1j * rng.standard_normal(X.shape))
        n = 120
        true = np.linspace([-0.9 * dx, -2.6 * dz], [0.9 * dx, 2.6 * dz], n)  # the bubble drifts across two pixel edges
        frames = [np.abs(psf(X, Z, p) + noise) for p in true]

        def fit(img):
            """The paper's sub-pixel step: a 2nd-order polynomial fit on the 5 x 5 pixels around the brightest one."""
            i, j = np.unravel_index(img.argmax(), img.shape)
            v, u = np.mgrid[-2:3, -2:3]
            A = np.c_[np.ones(25), u.ravel(), v.ravel(), u.ravel() ** 2, (u * v).ravel(), v.ravel() ** 2]
            a, b, c, d, e, f = np.linalg.lstsq(A, img[i - 2:i + 3, j - 2:j + 3].ravel(), rcond=None)[0]
            du, dv = np.linalg.solve([[2 * d, e], [e, 2 * f]], [-b, -c])
            assert abs(du) < 2 and abs(dv) < 2
            return np.array([X[i, j], Z[i, j]]), np.array([X[i, j] + du * dx, Z[i, j] + dv * dz])
        peak, est = map(np.array, zip(*map(fit, frames)))
        err_peak, err_fit = (np.hypot(*(p - true).T).max() * 1e6 for p in (peak, est))
        assert err_peak > dx / 2 * 1e6 and err_fit < err_peak / 8, (err_peak, err_fit)  # the brightest pixel is off by half a pixel or more

        side, mid = 4.8, np.array([-2.4, 0.4, 0])
        s = side / (nx * dx)  # scene units per metre
        to = lambda p: mid + np.array([p[0] * s, -p[1] * s, 0])
        k = ValueTracker(0)
        at = lambda: int(round(k.get_value()))
        img = picture(gray(frames[0]), side, nz * dz * s, mid, "nearest")
        img.add_updater(lambda m: setattr(m, "pixel_array", gray(frames[at()])))
        box = always_redraw(lambda: Rectangle(width=dx * s, height=dz * s, color=ROSE, stroke_width=5).move_to(to(peak[at()])))
        trail = lambda ps, color: VMobject(color=color, stroke_width=5).set_points_as_corners([to(p) for p in ps])
        trails = always_redraw(lambda: VGroup(trail(peak[:at() + 1], ROSE), trail(est[:at() + 1], AMBER)) if at() else VGroup())
        cross = always_redraw(lambda: VGroup(*[Line(to(est[at()]) + d, to(est[at()]) - d, color=AMBER, stroke_width=6)
                                              for d in (np.array([0.22, 0.22, 0]), np.array([0.22, -0.22, 0]))]))
        bar = Line(to([-2 * dx, 13.4 * dz]), to([-2 * dx + LAM, 13.4 * dz]), color=INK, stroke_width=5)
        legend = VGroup(
            VGroup(Square(0.32, color=ROSE, stroke_width=5), text("brightest pixel", 30)).arrange(RIGHT, buff=0.3),
            text(f"off by up to {err_peak:.0f} µm", 28, MUTED),
            VGroup(VGroup(*[Line(d, -d, color=AMBER, stroke_width=6) for d in (np.array([0.16, 0.16, 0]), np.array([0.16, -0.16, 0]))]),
                   text("5 × 5 parabola fit", 30)).arrange(RIGHT, buff=0.3),
            text(f"off by at most {err_fit:.0f} µm", 28, MUTED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.25).move_to([3.4, 0.6, 0], aligned_edge=ORIGIN)
        legend[2].shift(0.35 * DOWN)
        legend[3].shift(0.35 * DOWN)
        self.add(img, trails, box, cross, legend, bar, text("λ = 0.75 mm", 28, MUTED).next_to(bar, RIGHT, 0.25),
                 text("one bubble at 40 mm depth", 28, MUTED).move_to([mid[0], 3.35, 0]))
        say = captioner(self, "one bubble: a blurry spot, a wavelength tall")
        self.wait(1.0)
        self.play(say("it drifts: the brightest pixel jumps, the fit glides"), run_time=0.4)
        self.play(k.animate.set_value(n - 1), rate_func=linear, run_time=3.6)
        self.play(say("blurry image, precise position"), run_time=0.5)
        self.wait(1.2)
        self.play(k.animate.set_value(0), say("one bubble: a blurry spot, a wavelength tall"), run_time=0.6)


class Accumulation(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Simulated, with made-up vessels in a 6 × 6 mm window. Each bubble is drawn with the paper's PSF model, localized
    with a 20 µm error, and linked to its own position in the previous frame, which skips the matching a real
    tracker has to do. The map draws each track as a line and blurs it with the paper's 62 µm kernel. At the end,
    the left panel sums every frame's echo power, roughly what a conventional Doppler image of the same flow shows.
    Two of the vessels run 0.35 mm apart, like the close pair in Fig. 1i: the summed image shows one blurred vessel,
    the map two. The clip covers 438 frames, about half a second at 800 Hz; the paper's maps use 24 s to 2 min 15 s.
    """
    def construct(self):
        mm, half = 1e-3, 3e-3  # a 6 x 6 mm window around 40 mm depth
        s = np.linspace(0, 1, 600)[:, None]

        def curve(*pts):  # a quadratic Bezier, in mm
            a, b, c = (np.array(p) * mm for p in pts)
            return (1 - s) ** 2 * a + 2 * (1 - s) * s * b + s ** 2 * c

        spine = curve((-0.7, -1.9), (0.6, 0.6), (-0.2, 3.3))
        normal = np.gradient(spine, axis=0)[:, ::-1] * [1, -1]
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        gap = 0.35 * mm  # the two close vessels; Fig. 1i shows a pair this far apart
        vessels = [curve((-3.3, -2.3), (0, -1.2), (3.3, -2.1)), spine + gap / 2 * normal, spine - gap / 2 * normal,
                   curve((1.4, -1.75), (1.8, 0.4), (3.3, 1.2)), curve((-3.3, 0.6), (-2.2, 1.6), (-1.6, 3.3))]

        # Bubbles: evenly spaced starts with jitter, and a speed each.
        rng = np.random.default_rng(4)
        n_acq, per = 438, 5  # acquisition frames; 5 of them per video frame after the first 48
        bubbles = []
        for v, path in enumerate(vessels):
            length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
            for t0 in np.arange(-60, n_acq, 70) + rng.uniform(0, 40) + rng.uniform(-10, 10, len(np.arange(-60, n_acq, 70))):
                bubbles.append((v, t0, rng.uniform(0.10, 0.16) * mm / length))

        def where(b, f):
            v, t0, rate = b
            u = (f - t0) * rate
            if not 0 <= u <= 1:
                return None
            return np.array([np.interp(u * (len(s) - 1), np.arange(len(s)), vessels[v][:, i]) for i in (0, 1)])

        true = [[where(b, f) for b in bubbles] for f in range(n_acq)]
        found = [[None if p is None else p + rng.normal(0, 20e-6, 2) for p in row] for row in true]  # localization error

        g = np.linspace(-half, half, 121)
        GX, GZ = np.meshgrid(g, g)
        live = lambda f: sum((psf(GX, GZ, p) for p in true[f] if p is not None), np.zeros_like(GX))
        summed = np.sqrt(sum(live(f) ** 2 for f in range(n_acq)))  # every frame's echo power, added: the blurred vessels

        # The density map: each track drawn as a line on a 20 µm grid, then blurred by the paper's 62 µm kernel.
        px = 20e-6
        n_map = int(round(2 * half / px))
        counts = np.zeros((n_map, n_map))
        maps = []
        shown = [*range(48), *range(48 + per - 1, n_acq, per)]
        for f in range(n_acq):
            for b in range(len(bubbles)):
                a, c = (found[f - 1][b] if f else None), found[f][b]
                if a is not None and c is not None:
                    seg = np.linspace(a, c, max(2, int(np.linalg.norm(c - a) / 10e-6)))
                    i, j = ((seg[:, 1] + half) / px).astype(int), ((seg[:, 0] + half) / px).astype(int)
                    ok = (i >= 0) & (i < n_map) & (j >= 0) & (j < n_map)
                    np.add.at(counts, (i[ok], j[ok]), 1)
            if f in shown:
                maps.append(gaussian_filter(counts, 62e-6 / px))

        def hot(m, g0=0.4):  # black -> amber -> pale, saturating
            v = 1 - np.exp(-m / g0)
            lo, hi = np.clip(v / 0.7, 0, 1)[..., None], np.clip((v - 0.7) / 0.3, 0, 1)[..., None]
            rgb = lo * np.array([224, 176, 0]) * (1 - hi) + hi * np.array([255, 246, 208])
            return np.dstack([rgb.astype(np.uint8), np.full(m.shape, 255, np.uint8)])

        # The point: across the close pair, the summed image has one peak and the map has two.
        def peaks(row):
            return np.count_nonzero((row[1:-1] > row[:-2]) & (row[1:-1] >= row[2:]) & (row[1:-1] > 0.5 * row.max()))
        zc = 1.2 * mm
        xc = np.interp(zc, spine[:, 1], spine[:, 0])
        cut_s = summed[np.argmin(np.abs(g - zc)), np.abs(g - xc) < 1.2 * mm]
        mg = np.linspace(-half, half, n_map)
        cut_m = maps[-1][np.argmin(np.abs(mg - zc)), np.abs(mg - xc) < 1.2 * mm]
        assert peaks(cut_s) == 1 and peaks(cut_m) == 2, (peaks(cut_s), peaks(cut_m))

        size, lc, rc = 4.6, np.array([-3.0, 0.45, 0]), np.array([3.0, 0.45, 0])
        to = lambda p: lc + np.array([p[0] / half * size / 2, -p[1] / half * size / 2, 0])
        k = ValueTracker(0)
        at = lambda: min(int(round(k.get_value())), len(shown) - 1)
        frame = picture(gray(live(0), ref=1.0), size, size, lc)
        frame.add_updater(lambda m: setattr(m, "pixel_array", gray(live(shown[at()]), ref=1.0)))
        dots = always_redraw(lambda: VGroup(*[Dot(to(p), radius=0.06, color=AMBER) for p in found[shown[at()]]
                                              if p is not None and np.abs(p).max() < half]))
        dmap = picture(hot(maps[0]), size, size, rc)
        dmap.add_updater(lambda m: setattr(m, "pixel_array", hot(maps[at()])))
        blur = picture(gray(summed), size, size, lc)
        under = lambda s, c: text(s, 30).move_to(c + np.array([0, -size / 2 - 0.4, 0]))
        left, left_sum = under("one frame", lc), under("all frames, summed", lc)
        self.add(frame, dots, dmap, left, under("centres, linked into tracks", rc),
                 text("what the scanner sees", 30, MUTED).move_to([lc[0], 3.3, 0]), text("what ULM keeps", 30, MUTED).move_to([rc[0], 3.3, 0]))
        say = captioner(self, "each frame: a few bubbles, each a blurry spot", y=-3.45)
        self.wait(0.6)
        self.play(k.animate.set_value(47), rate_func=linear, run_time=1.6)
        self.play(k.animate.set_value(60), say("frame after frame, the tracks fill the vessels"), rate_func=linear, run_time=0.4)
        self.play(k.animate.set_value(len(shown) - 1), rate_func=linear, run_time=2.2)
        frame.clear_updaters()
        self.play(FadeOut(dots), FadeIn(blur), FadeOut(left), FadeIn(left_sum), say("summed blurry frames merge the close pair"), run_time=0.6)
        self.wait(1.6)
        k.set_value(0)
        frame.pixel_array = gray(live(0), ref=1.0)
        self.play(FadeOut(blur), FadeIn(dots), FadeOut(left_sum), FadeIn(left), say("each frame: a few bubbles, each a blurry spot"), run_time=0.6)


class SkullAberration(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Simulated: one bubble 40 mm deep and 2 mm off axis under the paper's 96-element, 0.2 mm pitch array, one
    diverging wave from a virtual source 11.44 mm behind it, and a 2-cycle 2 MHz pulse. The skull is a made-up bone
    layer about 3 mm thick whose thickness varies by up to ±0.45 mm, applied as a phase screen on the way back only.
    It shifts the echoes by up to about 130 ns, a quarter of a period. The correction follows the Methods: flatten
    the echo with the straight-ray delays, cross-correlate each element with the mean, repeat. Here it recovers the
    shifts to within 1 ns; the peak rises 1.7 times and the lateral width at half maximum shrinks from 4.2 to 1.9
    mm. Both images are at 30 dB on the same scale. The drawing on the left is not to scale and its wavefront is
    schematic. The dots are the simulated shifts of every fourth element, early drawn up.
    """
    def construct(self):
        # The skull as a near-field phase screen (page 6): a bone layer of varying thickness right under the array.
        # Bone is twice as fast, so each element's echo arrives early by thickness x (1/c_bone - 1/c).
        assert C_BONE == 2 * C
        thick = lambda x: 3e-3 + 0.3e-3 * np.sin(2 * PI * x / 14e-3 + 0.7) + 0.15e-3 * np.sin(2 * PI * x / 6e-3 + 2.1)
        delay = thick(X_EL) * (1 / C_BONE - 1 / C)
        delay -= delay.mean()  # a common shift only moves the image in depth

        fs, t = 40e6, np.arange(4000) / 40e6
        pulse = lambda u: np.sin(2 * PI * F0 * u) * np.sin(PI * F0 * u / 2) ** 2 * ((u >= 0) & (u < 2 / F0))  # 2 cycles at 2 MHz
        d_tx = lambda x, z: np.hypot(x, z - Z_VS) + Z_VS  # diverging wave: distance from the virtual source, minus the part behind the array
        bub = np.array([2e-3, 40e-3])
        geo = (d_tx(*bub) + np.hypot(X_EL - bub[0], bub[1])) / C + 1 / F0  # straight-ray arrival of the pulse's center
        rng = np.random.default_rng(3)
        rf = pulse(t - (geo - 1 / F0 + delay)[:, None]) + 0.01 * rng.standard_normal((N_EL, len(t)))
        iq = hilbert(rf, axis=1)

        def das(px, pz, corr):
            tau = (d_tx(px, pz)[..., None] + np.hypot(X_EL - px[..., None], pz[..., None])) / C + 1 / F0 + corr
            i0 = np.clip((tau * fs).astype(int), 0, len(t) - 2)
            f = tau * fs - i0
            return np.abs((iq[np.arange(N_EL), i0] * (1 - f) + iq[np.arange(N_EL), i0 + 1] * f).sum(-1))

        # The paper's estimate: flatten the bubble's wavefront with the expected delays, cross-correlate each element
        # with the mean, keep the leftover shift, and repeat.
        est, w = np.zeros(N_EL), np.arange(-80, 81) / fs
        for _ in range(3):
            flat = np.array([np.interp(geo[i] + est[i] + w, t, rf[i]) for i in range(N_EL)])
            for i, tr in enumerate(flat):
                cc = np.correlate(tr, flat.mean(0), "full")
                m = cc.argmax()
                est[i] += (m - (len(w) - 1) + 0.5 * (cc[m - 1] - cc[m + 1]) / (cc[m - 1] - 2 * cc[m] + cc[m + 1])) / fs
            est -= est.mean()
        assert np.sqrt(np.mean((est - delay) ** 2)) < 1e-9 and 125e-9 < np.abs(delay).max() < 140e-9  # up to ~130 ns, a quarter period

        u = np.linspace(-2.5e-3, 2.5e-3, 121)
        PX, PZ = np.meshgrid(bub[0] + u, bub[1] + u)
        before, after = das(PX, PZ, 0), das(PX, PZ, est)
        width = lambda im: np.count_nonzero(im[np.unravel_index(im.argmax(), im.shape)[0]] >= im.max() / 2)
        assert after.max() > 1.6 * before.max() and width(before) > 2 * width(after), (after.max() / before.max(), width(before), width(after))
        ref = after.max()  # both shown on the same scale, so the blurred one is also dimmer

        # Left: a not-to-scale drawing of the same bone profile, and the echo crossing it.
        top, bx, by = 2.6, -2.9, -1.7  # array height, bubble
        ax = lambda x: bx + 0.3 + 4.8 * x / APERTURE  # array position (m) to scene x
        face = lambda sx: top - 0.15 - (0.6 + 1.2 * (thick((sx - bx - 0.3) * APERTURE / 4.8) - 3e-3) / 1e-3)  # bone's lower face
        xs = np.linspace(ax(X_EL[0]) - 0.15, ax(X_EL[-1]) + 0.15, 120)
        skull = Polygon(*[[x, top - 0.15, 0] for x in xs], *[[x, face(x), 0] for x in xs[::-1]], stroke_width=0).set_fill(BONE, 1)
        drawn = np.arange(2, N_EL, 4)  # 24 of the 96 elements
        elems = VGroup(*[Rectangle(width=0.14, height=0.14, stroke_width=0).set_fill(INK, 1).move_to([ax(X_EL[i]), top, 0]) for i in drawn])
        bubble = Dot([bx, by, 0], radius=0.12, color=AMBER)

        def ray(a):  # along direction a from the bubble: where it enters the bone, and where it reaches the array
            d = np.array([np.cos(a), np.sin(a)])
            q = np.linspace(0, 8, 1600)
            enter = q[np.argmax(by + q * d[1] >= np.array([face(bx + v * d[0]) for v in q]))]
            return d, enter, (top - 0.15 - by) / d[1]

        rays = [ray(a) for a in np.linspace(0.08 * PI, 0.92 * PI, 120)]

        def front(r):  # the echo at "time" r: distance from the bubble, with the stretch in bone covered twice as fast
            segs, cur = VGroup(), []
            for d, enter, end in rays:
                q = r if r <= enter else enter + 2 * (r - enter)
                if q < end and xs[0] < bx + q * d[0] < xs[-1]:
                    cur.append([bx + q * d[0], by + q * d[1], 0])
                elif cur:
                    segs.add(VMobject(color=AMBER, stroke_width=4).set_points_smoothly(cur) if len(cur) > 2 else VMobject())
                    cur = []
            if len(cur) > 2:
                segs.add(VMobject(color=AMBER, stroke_width=4).set_points_smoothly(cur))
            return segs

        # Right top: each drawn element's arrival minus the straight-ray one, early drawn up.
        dy, mid_y = 0.009, 1.9  # scene units per ns
        ex = lambda j: 0.8 + 4.2 * j / (len(drawn) - 1)
        zero = DashedLine([0.6, mid_y, 0], [5.2, mid_y, 0], color=MUTED, stroke_width=2)
        marks = [Dot([ex(j), mid_y - dy * est[i] * 1e9, 0], radius=0.08, color=AMBER) for j, i in enumerate(drawn)]
        arrive = []  # when the drawn front reaches each drawn element
        for i in drawn:
            d, enter, end = ray(np.arctan2(top - 0.15 - by, ax(X_EL[i]) - bx))
            arrive.append(enter + (end - enter) / 2)
        scale = VGroup(Line([5.45, mid_y, 0], [5.45, mid_y + dy * 100, 0], color=INK, stroke_width=4), text("100 ns", 26).move_to([5.45, mid_y - 0.3, 0]))
        size, ic = 2.5, np.array([2.9, -0.8, 0])
        black = Square(size, stroke_width=0).set_fill("#000000", 1).move_to(ic)
        img_b, img_a = picture(gray(before, ref=ref), size, size, ic), picture(gray(after, ref=ref), size, size, ic)
        lab = lambda s: text(s, 28).next_to(black, DOWN, 0.15)
        lab_b, lab_a = lab("straight-ray delays"), lab("delays corrected")
        bone_key = VGroup(Square(0.3, stroke_width=0).set_fill(BONE, 1), text("bone ≈ 3,000 m/s", 26, MUTED)).arrange(RIGHT, buff=0.2)
        self.add(skull, elems, bubble, zero, scale, black, bone_key.move_to([bx, 0.75, 0]),
                 text("brain ≈ 1,500 m/s", 26, MUTED).move_to([bx, by - 0.5, 0]),
                 text("medium, not to scale", 28, MUTED).move_to([bx, 3.35, 0]),
                 text("arrival − expected, per element", 28, MUTED).move_to([2.9, 3.35, 0]))
        say = captioner(self, "a bubble's echo crosses the skull on its way back", y=-3.4)
        self.wait(0.6)

        r = ValueTracker(0.05)
        wave = always_redraw(lambda: front(r.get_value()))
        shown = VGroup()

        def record(m):
            for mark, h in zip(marks, arrive):
                if r.get_value() >= h and mark not in m:
                    m.add(mark)
        shown.add_updater(record)
        self.add(wave, shown)
        self.play(r.animate.set_value(min(arrive) - 0.6), rate_func=linear, run_time=1.6)
        self.play(say("bone is faster: echoes arrive early where it's thick"), r.animate.set_value(min(arrive) - 0.45), rate_func=linear, run_time=0.3)
        self.play(r.animate.set_value(max(arrive) + 0.05), rate_func=linear, run_time=1.1)
        shown.clear_updaters()
        self.remove(wave)
        self.play(FadeIn(img_b), FadeIn(lab_b), say("straight-ray delays blur the bubble"), run_time=0.5)
        self.wait(0.9)
        self.play(say("shift each element back, beamform again: sharp"), run_time=0.4)
        self.play(*[m.animate.set_y(mid_y) for m in marks], FadeOut(img_b), FadeIn(img_a), FadeOut(lab_b), FadeIn(lab_a), run_time=0.8)
        self.wait(1.5)
        self.play(*[FadeOut(m) for m in marks], FadeOut(img_a), FadeOut(lab_a), say("a bubble's echo crosses the skull on its way back"), run_time=0.6)


class AcquisitionTiming(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Drawn to the paper's numbers (page 12). Pulses go out at 4,900 Hz, the paper's "typical" maximum for the imaging
    depth, in groups of four, one per virtual source. Each group is summed into one compound frame, and groups
    repeat at 800 Hz. Four pulses take 816 µs of each 1.25 ms frame, so there is a gap before the next group: the
    two rates are consistent. Then 1 s of imaging and 1 s off while the raw data are written to disk, repeated for
    24 s to 2 min 15 s depending on the patient. Zoomed out, each 1 s block holds 800 frames.
    """
    def construct(self):
        prf, fr, burst = 4900, 800, 1.0  # pulses per second, compound frames per second, seconds on (then as long off)
        assert 4 / prf < 1 / fr  # four pulses fit in a frame period, with time to spare
        assert round(1e6 / prf) == 204 and 1 / fr == 1.25e-3 and fr * burst == 800
        colors = [AMBER, TEAL, INDIGO, ROSE]  # one per virtual source
        y, x0, w = 0.5, -5.4, 10.8  # the time axis
        span = ValueTracker(np.log10(2.9e-3))  # seconds shown, log10
        S = lambda: 10 ** span.get_value()
        tx = lambda tt: x0 + w * (tt + 0.03 * S()) / S()

        def draw():
            sp = S()
            fade = np.clip((np.log10(0.02) - np.log10(sp)) / 0.6, 0, 1)  # ticks give way to solid bursts as we zoom out
            out = VGroup(Line([x0, y, 0], [x0 + w, y, 0], color=LINE, stroke_width=3))
            if fade > 0:
                for f in range(int(min(sp, burst) * fr) + 1):
                    for j in range(4):
                        tt = f / fr + j / prf
                        if tt < 0.97 * sp:
                            out.add(Line([tx(tt), y, 0], [tx(tt), y + 1.0, 0], color=colors[j], stroke_width=6, stroke_opacity=fade))
            for n in range(3):
                a, b = tx(2 * n), tx(min(2 * n + burst, 0.97 * sp))
                if a < x0 + w and b > a:
                    out.add(Rectangle(width=b - a, height=1.0, stroke_width=0).set_fill(TEAL, 0.85 * (1 - fade)).move_to([(a + b) / 2, y + 0.5, 0]))
            label = f"{sp * 1e3:,.0f} ms" if sp < 1 else f"{sp:.1f} s"
            out.add(text("0", 26, MUTED).move_to([tx(0), y - 0.35, 0]), text(label, 26, MUTED).move_to([x0 + w - 0.4, y - 0.35, 0]))
            return out

        self.add(always_redraw(draw))
        nums = VGroup(*[text(str(j + 1), 26, colors[j]).move_to([tx(j / prf), y + 1.3, 0]) for j in range(4)])
        brace = lambda a, b, s, yy: VGroup(BraceBetweenPoints([tx(b), yy, 0], [tx(a), yy, 0], color=INK), text(s, 28).move_to([(tx(a) + tx(b)) / 2, yy + 0.75, 0]))
        b1 = brace(0, 1 / prf, "204 µs", y + 1.6)
        b2 = VGroup(BraceBetweenPoints([tx(0), y - 0.75, 0], [tx(1 / fr), y - 0.75, 0], color=INK),
                    text("1.25 ms: one compound frame", 28).move_to([(tx(0) + tx(1 / fr)) / 2, y - 1.5, 0]))
        heads = text("virtual source", 26, MUTED).move_to([tx(1.5 / prf), y + 2.95, 0])
        at_end = lambda tt: x0 + w * (tt + 0.03 * 4.2) / 4.2  # tx once zoomed out to 4.2 s
        on = text("1 s on: 800 frames", 28).move_to([at_end(0.5), y + 1.5, 0])
        off = text("1 s off: raw data to disk", 28).move_to([at_end(1.5), y - 0.9, 0])
        say = captioner(self, "4 pulses at 4,900 Hz, one from each virtual source")
        self.add(nums, heads, b1)
        self.wait(1.3)
        self.play(FadeIn(b2), say("they make one frame; frames repeat at 800 Hz"), run_time=0.5)
        self.wait(1.1)
        self.play(FadeOut(nums), FadeOut(heads), FadeOut(b1), FadeOut(b2), run_time=0.3)
        self.play(say("800 frames make a 1 s burst, then a 1 s pause"), run_time=0.4)
        self.play(span.animate.set_value(np.log10(4.2)), run_time=1.8)
        self.play(FadeIn(on), FadeIn(off), run_time=0.4)
        self.wait(1.4)
        self.play(FadeOut(on), FadeOut(off), run_time=0.3)
        self.play(span.animate.set_value(np.log10(2.9e-3)), say("4 pulses at 4,900 Hz, one from each virtual source"), run_time=0.8)
        self.play(FadeIn(nums), FadeIn(heads), FadeIn(b1), run_time=0.3)
