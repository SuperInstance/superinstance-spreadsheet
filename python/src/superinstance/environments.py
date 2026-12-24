"""
Built-in environments — classic game theory and decision problems.

Each environment is a decision problem that scores ternary strategies.
These are the standard testbeds from the browser spreadsheet, but
usable from Python with no browser needed.
"""

from __future__ import annotations

import random
from typing import Sequence

from .core import Environment, Strategy


class PrisonersDilemma(Environment):
    """
    Iterated Prisoner's Dilemma.

    Strategy weights map to cooperate (+1) or defect (-1).
    Scoring: CC=3/3, CD=0/5, DC=5/0, DD=1/1 (per round).

    The ternary encoding captures the key insight:
    +1 = always cooperate, -1 = always defect, 0 = mixed/tit-for-tat-like.
    """

    def __init__(self, rounds: int = 10, noise: float = 0.0, name: str = "prisoners_dilemma") -> None:
        super().__init__(name=name)
        self.rounds = rounds
        self.noise = noise  # probability of flipped action

    def score(self, strategy: Strategy) -> float:
        # Strategy's choice: positive weights = cooperate, negative = defect
        coop_weight = sum(1 for w in strategy.w if w > 0)
        defect_weight = sum(1 for w in strategy.w if w < 0)

        # Map to cooperate probability
        if coop_weight + defect_weight == 0:
            coop_prob = 0.5
        else:
            coop_prob = coop_weight / (coop_weight + defect_weight + len(strategy.w) * 0.1)

        total = 0.0
        for _ in range(self.rounds):
            # Strategy cooperates with coop_prob
            i_coop = random.random() < coop_prob
            if self.noise > 0 and random.random() < self.noise:
                i_coop = not i_coop

            # Opponent plays tit-for-tat (simplified: mostly cooperate)
            opp_coop = random.random() < 0.7

            if i_coop and opp_coop:
                total += 3
            elif i_coop and not opp_coop:
                total += 0
            elif not i_coop and opp_coop:
                total += 5
            else:
                total += 1

        return total / self.rounds


class StagHunt(Environment):
    """
    Stag Hunt — coordination game.

    +1 weights push toward stag (high payoff if both coordinate).
    -1 weights push toward hare (safe individual payoff).
    The challenge: will ternary agents discover coordination?
    """

    def __init__(self, coordination_bonus: float = 2.0, name: str = "stag_hunt") -> None:
        super().__init__(name=name)
        self.bonus = coordination_bonus

    def score(self, strategy: Strategy) -> float:
        stag_weight = sum(w for w in strategy.w if w > 0)
        hare_weight = sum(-w for w in strategy.w if w < 0)

        # Probability of choosing stag
        stag_prob = (stag_weight + len(strategy.w)) / (2 * len(strategy.w))
        stag_prob = max(0.0, min(1.0, stag_prob))

        i_stag = random.random() < stag_prob
        # Other players' coordination probability (environment models this)
        others_coord = random.random() < 0.5

        if i_stag:
            if others_coord:
                return 4.0 + self.bonus  # Stag success!
            else:
                return 0.0  # Failed stag hunt
        else:
            return 2.0  # Safe hare


class MatchingPennies(Environment):
    """
    Matching Pennies — zero-sum game.

    +1 = choose heads, -1 = choose tails, 0 = random.
    Tests whether agents can learn mixed strategies.
    """

    def __init__(self, name: str = "matching_pennies") -> None:
        super().__init__(name=name)

    def score(self, strategy: Strategy) -> float:
        heads_weight = sum(w for w in strategy.w)
        heads_prob = (heads_weight + len(strategy.w)) / (2 * len(strategy.w))
        heads_prob = max(0.0, min(1.0, heads_prob))

        i_heads = random.random() < heads_prob
        opp_heads = random.random() < 0.5  # Random opponent

        return 1.0 if i_heads == opp_heads else 0.0


class RandomEnvironment(Environment):
    """
    Random environment — baseline for testing.

    Each dimension has a random weight. Strategies that align with
    the hidden weights score higher.
    """

    def __init__(self, n: int = 4, seed: int | None = None, name: str = "random") -> None:
        super().__init__(name=name)
        rng = random.Random(seed)
        self.hidden = [rng.uniform(-1, 1) for _ in range(n)]
        self.noise_std = 0.1

    def score(self, strategy: Strategy) -> float:
        # Dot product of strategy weights with hidden weights + noise
        dot = sum(w * h for w, h in zip(strategy.w, self.hidden))
        noise = random.gauss(0, self.noise_std)
        # Normalize to [0, 1]
        return max(0.0, min(1.0, (dot + len(strategy.w)) / (2 * len(strategy.w)) + noise))

    def optimal_strategy(self) -> Strategy:
        """Return the theoretically optimal strategy for this environment."""
        return Strategy([1 if h > 0 else -1 for h in self.hidden])


class MarketEnvironment(Environment):
    """
    Simulated market — strategies are trading decisions.

    +1 = buy, -1 = sell, 0 = hold. The market has hidden regimes
    (bull/bear/sideways) that shift over time.
    """

    def __init__(self, volatility: float = 0.3, n_assets: int = 4, name: str = "market") -> None:
        super().__init__(name=name)
        self.volatility = volatility
        self.n_assets = n_assets
        # Hidden asset returns (regime)
        self.returns = [random.gauss(0.02, volatility) for _ in range(n_assets)]

    def score(self, strategy: Strategy) -> float:
        # Strategy buys (+1) assets with positive returns, sells (-1) those with negative
        pnl = 0.0
        for w, r in zip(strategy.w, self.returns):
            pnl += w * r
        # Add noise and normalize
        noise = random.gauss(0, self.volatility * 0.5)
        return max(0.0, min(1.0, 0.5 + pnl + noise))
