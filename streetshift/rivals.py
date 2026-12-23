"""The simple rules a trained network has to beat.

Each one learns from a training table, then gives every match a risk (higher = trust it less) and
two error bars in meters (east, south). A blank patch gets endless risk and endless bars: "cannot tell".
"""

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from streetshift.dataset import Table

BAD_M = 1.0
BINS = 20


def signals(t: Table) -> np.ndarray:
    """The warning signs on a log scale: three about the patch, six about the wider area. The network gets these too."""
    near = np.stack([np.maximum(t.ratio, 0.05), t.back_px + 0.05, t.neighbor_px + 0.05], 1)
    return np.log(np.concatenate([near, t.wide_signs + 0.05], 1))


class Rival:
    """Bars come from how large errors were, in training, among matches of similar risk."""

    def learn(self, train: Table) -> None:
        pass

    def score(self, t: Table) -> np.ndarray:
        raise NotImplementedError

    def risk(self, t: Table) -> np.ndarray:
        return np.where(t.blank, np.inf, self.score(t))

    def fit(self, train: Table) -> "Rival":
        self.learn(train)
        seen = ~train.blank
        risk = self.risk(train)[seen]
        self.edges = np.quantile(risk, np.linspace(0, 1, BINS + 1)[1:-1])
        which, error = np.digitize(risk, self.edges), np.abs(train.error_m[seen])
        overall = np.quantile(error, 0.9, axis=0)
        self.sizes = np.stack([np.quantile(error[which == b], 0.9, axis=0) if (which == b).any() else overall
                               for b in range(BINS)])
        return self

    def bars(self, t: Table) -> np.ndarray:
        return np.where(t.blank[:, None], np.inf, self.sizes[np.digitize(self.risk(t), self.edges)])


class Fixed(Rival):
    def fit(self, train: Table) -> "Rival":
        self.size = np.quantile(np.abs(train.error_m), 0.9, axis=0)
        return self

    def score(self, t: Table) -> np.ndarray:
        return np.random.default_rng(20261222).random(len(t))  # nothing to go on: a random but repeatable order

    def bars(self, t: Table) -> np.ndarray:
        return np.where(t.blank[:, None], np.inf, self.size)


class Peak(Rival):
    def score(self, t: Table) -> np.ndarray:
        return -t.ratio


class Backward(Rival):
    def score(self, t: Table) -> np.ndarray:
        return t.back_px


class Neighbors(Rival):
    def score(self, t: Table) -> np.ndarray:
        return t.neighbor_px


class Logistic(Rival):
    def learn(self, train: Table) -> None:
        self.model = make_pipeline(StandardScaler(), LogisticRegression()).fit(signals(train), train.miss_m > BAD_M)

    def score(self, t: Table) -> np.ndarray:
        return self.model.decision_function(signals(t))


class Trees(Rival):
    """Boosted trees on the same signs. A learned model, so it is reported beside the network, not as a simple rule."""

    def learn(self, train: Table) -> None:
        self.model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, min_samples_leaf=200, random_state=0)
        self.model.fit(signals(train), np.log(train.miss_m + 0.05))

    def score(self, t: Table) -> np.ndarray:
        return self.model.predict(signals(t))


RIVALS = {"fixed": Fixed, "peak": Peak, "backward": Backward, "neighbors": Neighbors, "logistic": Logistic}
