# Clip for the SimSiam notes. Re-render with: python anim-src/render.py simsiam
# Both panels train the shared toy (ssl_common.py: six made-up images, a 2D linear encoder, noise for augmentation)
# from the same start, with real gradient steps; they differ only in the stop-gradient. Illustrative: it shows the
# effect in a toy, and says nothing about why stop-gradient works (the paper's EM-like account is a hypothesis).
from ssl_common import *

L, R = np.array([-3, 0.1, 0]), np.array([3, 0.1, 0])
STEPS = 240


class StopGradient(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    Illustrative only. The toy from the SimCLR and BYOL clips: six made-up images, a linear map into 2D as the
    encoder, noise for augmentation, the same start on both sides and real gradient steps. Both sides have the
    predictor and the symmetrized loss, and differ only in whether the gradient also flows into the target view.
    Without stop-gradient every image reaches one point and the standard deviation of the normalized outputs drops
    to 0. With it the points stay spread, at 0.71, which is 1/√d for d = 2. Over ten random seeds the left side
    collapses in 7. The right side never does, though in 5 it ends bunched to one side (std 0.23 to 0.35). The toy
    shows the effect, not the reason, and does not test the EM-like hypothesis.
    """
    def construct(self):
        runs = {L[0]: train("nostop", STEPS), R[0]: train("simsiam", STEPS)}
        assert spread(runs[L[0]][-1][0]) < 0.005 and spread(runs[R[0]][-1][0]) > 0.2
        seeds = outcomes("nostop"), outcomes("simsiam")  # the note's caption: collapse in 7 of 10; SimSiam never, bunched in 5
        bunched = seeds[1][seeds[1] < 0.4]
        assert (seeds[0] < 0.02).sum() == 7 and len(bunched) == 5 and (bunched.min().round(2), bunched.max().round(2)) == (0.23, 0.35), seeds

        k = ValueTracker(0)
        at = lambda: int(k.get_value())
        for c, title, sub in [(L, "no stop-gradient", "gradient into both views"), (R, "stop-gradient", "target view held fixed")]:
            hist = runs[c[0]]
            self.add(ring(c), always_redraw(lambda c=c, h=hist: view_dots(c, h[at()][0])),
                     text(title, 34, weight=BOLD).move_to([c[0], 3.3, 0]), text(sub, 28, MUTED).move_to([c[0], 2.75, 0]),
                     always_redraw(lambda c=c, h=hist: text(f"output std {spread(h[at()][0]):.2f}", 32).move_to([c[0], -2.35, 0])))
        say = captioner(self, "same toy, same predictor, one change")
        self.wait(0.8)
        self.play(say("no stop-gradient: one point, std 0"), k.animate.set_value(90), rate_func=linear, run_time=1.6)
        self.play(k.animate.set_value(STEPS), rate_func=linear, run_time=2.0)
        self.play(say("a toy: it shows the effect, not the reason"), run_time=0.4)
        self.wait(1.4)
        # Back to the first frame.
        self.play(say("same toy, same predictor, one change"), k.animate.set_value(0), run_time=0.6)
        self.wait(0.2)  # end exactly on the first frame
