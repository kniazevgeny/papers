# Clip for the U-Net notes. Re-render with: python anim-src/render.py unet
# A two-level toy U. Every feature map is drawn as a grey picture of one made-up cell at that map's
# resolution: 2x2 averaging stands in for conv + pooling, bilinear zoom for the up-convolution, and
# "with skips" simply takes the boundary from the encoder map. Real maps have 64-1024 channels.
import numpy as np
from manim import *
from scipy.ndimage import zoom

INK, MUTED, LINE = "#1d1d1f", "#6e6b63", "#d9d6ce"
AMBER = "#e0b000"  # Core idea
FONT = "Helvetica Neue"

N = 16  # input pixels per side
yy, xx = (np.mgrid[:N, :N] + 0.5) / N - 0.5
CELL = (np.hypot(xx, yy) < 0.3 + 0.12 * np.cos(4 * np.arctan2(yy, xx) + 0.4)).astype(float)  # a four-lobed cell
pool = lambda a: a.reshape(len(a) // 2, 2, len(a) // 2, 2).mean((1, 3))
up = lambda a: zoom(a, 2, order=1, grid_mode=True, mode="nearest")
ENC = [CELL, pool(CELL), pool(pool(CELL))]  # 16, 8, 4 pixels per side
BLUR = [up(up(ENC[2])), up(ENC[2])]  # decoder without skips, levels 0 and 1
SIDE = [2.6, 1.7, 1.1]  # drawn size per level, so coarser maps show bigger pixels
ENC_AT = [np.array([-4.3, 1.9, 0]), np.array([-2.3, -0.55, 0]), np.array([0, -2.35, 0])]
DEC_AT = [p * [-1, 1, 1] for p in ENC_AT[:2]]
# The point of the clip: the blurry output misses pixels the sharp one gets right.
assert ((BLUR[0] > 0.5) != CELL.astype(bool)).sum() >= 10


def text(s, size=32, color=INK, **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)


def frame(side, at):
    return Square(side, color=LINE, stroke_width=3).move_to(at)


def picture(values, side, at):
    n = len(values)
    px = VGroup(*[Square(side / n, stroke_width=0).set_fill(interpolate_color(ManimColor(WHITE), ManimColor(INK), v), 1)
                  for v in values.flatten()])
    return px.arrange_in_grid(n, n, buff=0).move_to(at)


def link(a, b, **kw):
    return Arrow(a, b, buff=0.12, stroke_width=5, max_tip_length_to_length_ratio=0.15, **kw)


class SkipConnections(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    A two-level toy U on a made-up 16 × 16 cell (the paper's network pools four times, not twice). Each feature map
    is drawn as a picture of the cell at that resolution; real maps have 64 to 1024 channels. Upsampling the coarse
    map alone gives a blurry boundary; the skips hand the decoder the encoder's map at the same resolution. In U-Net
    the decoder concatenates those features and learns how to combine them; here it simply takes the boundary from
    the skip.
    """
    def construct(self):
        frames = VGroup(*[frame(s, p) for s, p in zip(SIDE, ENC_AT)], *[frame(s, p) for s, p in zip(SIDE, DEC_AT)])
        heads = VGroup(text("input", 30, MUTED).next_to(frames[0], UP, 0.15), text("output", 30, MUTED).next_to(frames[3], UP, 0.15))
        enc = [picture(v, s, p) for v, s, p in zip(ENC, SIDE, ENC_AT)]
        blur = [picture(v, s, p) for v, s, p in zip(BLUR, SIDE, DEC_AT)]
        sharp = [picture(v, s, p) for v, s, p in zip(ENC, SIDE, DEC_AT)]
        down = [link(frames[i].get_bottom(), frames[i + 1].get_left(), color=MUTED) for i in (0, 1)]
        rise = [link(frames[2].get_right(), frames[4].get_bottom(), color=MUTED), link(frames[4].get_right(), frames[3].get_bottom(), color=MUTED)]
        skips = [DashedVMobject(link(frames[i].get_right(), frames[i + 3].get_left(), color=AMBER), num_dashes=14) for i in (0, 1)]
        caption = [text("a made-up cell, 16 × 16 pixels").move_to([0, -3.5, 0])]
        self.add(frames, heads, enc[0], caption[0])
        self.wait(0.8)

        def say(s):  # cross-fade, so one caption's letters never morph into the next one's
            old, caption[0] = caption[0], text(s).move_to(caption[0])
            return AnimationGroup(FadeOut(old), FadeIn(caption[0]))

        self.play(say("pool down: more context, less detail"), Succession(GrowArrow(down[0]), FadeIn(enc[1]), GrowArrow(down[1]), FadeIn(enc[2])), run_time=1.4)
        self.play(say("upsample alone: a blurry boundary"), Succession(GrowArrow(rise[0]), FadeIn(blur[1]), GrowArrow(rise[1]), FadeIn(blur[0])), run_time=1.4)
        self.wait(0.9)
        self.play(say("skips bring the fine detail back"), *[Create(s) for s in skips], run_time=0.7)
        self.play(*[FadeTransform(b, s) for b, s in zip(blur, sharp)], run_time=0.7)
        self.wait(1.5)
        # Back to the first frame, so the loop has no jump.
        self.play(say("a made-up cell, 16 × 16 pixels"), *[FadeOut(m) for m in (*enc[1:], *sharp, *down, *rise, *skips)], run_time=0.6)
