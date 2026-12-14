# Clip for the BYOL notes. Re-render with: python anim-src/render.py byol
# Both panels train the shared toy (ssl_common.py: six made-up images, a 2D linear encoder, noise for augmentation)
# from the same start, with real gradient steps. It shows what happens in this toy, not why BYOL avoids collapse.
from ssl_common import *

L, R = np.array([-3, 0.1, 0]), np.array([3, 0.1, 0])
STEPS = 240


class Collapse(Scene):
    """The clip in full. The note's caption keeps only what a reader needs not to be misled; the rest is recorded here.

    The toy from the SimCLR clips: six made-up images, a linear map into 2D as the encoder, noise for augmentation,
    the same start on both sides and real gradient steps. Left: only the positive term, with gradients into both
    views. Every image reaches one point and the loss reaches 0. Right: a predictor on the online side and a target
    that is a moving average of the online encoder, with no gradient (rings mark the target's output). The average
    uses τ = 0.99, faster than the paper's 0.996, to fit 240 steps. The points stay apart. This is the outcome in
    one toy, not an explanation, which the notes below discuss. Over ten random seeds the left side collapses in 7.
    The right side never does, though in one it ends bunched to one side.
    """
    def construct(self):
        plain, byol = train("naive", STEPS), train("byol", STEPS)
        loss = lambda W: cos_loss(SHOWN[0] @ W.T, SHOWN[1] @ W.T)  # the drawn views' |unit(z1) - unit(z2)|^2
        assert loss(plain[-1][0]) < 0.005 and spread(plain[-1][0]) < 0.01 and spread(byol[-1][0]) > 0.15
        seeds = outcomes("naive"), outcomes("byol")  # the note's caption: collapse in 7 of 10; BYOL never, bunched once
        assert (seeds[0] < 0.02).sum() == 7 and seeds[1].min() > 0.2 and (seeds[1] < 0.4).sum() == 1, seeds

        k = ValueTracker(0)
        at = lambda: int(k.get_value())

        def right():  # online views (dots) and the slow target's output for each image (rings)
            W, Wt = byol[at()]
            return VGroup(view_dots(R, W), *[dot(on_ring(R, X[i] @ Wt.T), HUES[i], hollow=True).scale(1.5) for i in range(N_IMG)])

        self.add(ring(L), ring(R), always_redraw(lambda: view_dots(L, plain[at()][0])), always_redraw(right),
                 text("positives only", 34, weight=BOLD).move_to([L[0], 3.3, 0]), text("BYOL", 34, weight=BOLD).move_to([R[0], 3.3, 0]),
                 text("pull the two views together", 28, MUTED).move_to([L[0], 2.75, 0]),
                 text("predictor + slow target (rings)", 28, MUTED).move_to([R[0], 2.75, 0]),
                 always_redraw(lambda: text(f"loss {loss(plain[at()][0]):.2f}", 32).move_to([L[0], -2.35, 0])))
        say = captioner(self, "same toy images, same start, no negatives")
        self.wait(0.8)
        self.play(say("left: every image slides to one point"), k.animate.set_value(90), rate_func=linear, run_time=1.6)
        self.play(say("right: the online net chases a slow copy"), k.animate.set_value(STEPS), rate_func=linear, run_time=2.0)
        self.play(say("loss 0 on the left: perfect, and useless"), run_time=0.4)
        self.wait(1.4)
        # Back to the first frame.
        self.play(say("same toy images, same start, no negatives"), k.animate.set_value(0), run_time=0.6)
        self.wait(0.2)  # end exactly on the first frame
