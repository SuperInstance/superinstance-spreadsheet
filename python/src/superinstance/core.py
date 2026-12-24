"""
Core engine — ternary strategies, environments, and the exhaustive search.

The killer insight: with N ternary weights in {-1, 0, +1}, the strategy space
has exactly 3^N elements. For N=4, that's 81 — enumerable in microseconds.
No gradient descent. No training loop. Just evaluate every strategy and rank.

This is what =EXHAUSTIVE() does in the browser spreadsheet, but faster and
with a clean Python API.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable, Sequence
import random


@dataclass(frozen=True, slots=True)
class Strategy:
    """
    A ternary strategy: N weights in {-1, 0, +1}.

    -1 = avoid, 0 = neutral, +1 = choose.

    >>> s = Strategy([1, -1, 0, 1])
    >>> s.best_action(4)
    0
    >>> s.w
    (1, -1, 0, 1)
    """
    w: tuple[int, ...]

    def __init__(self, weights: Sequence[int] | Strategy) -> None:
        if isinstance(weights, Strategy):
            object.__setattr__(self, "w", weights.w)
            return
        for v in weights:
            if v not in (-1, 0, 1):
                raise ValueError(f"Weight must be -1, 0, or +1, got {v}")
        object.__setattr__(self, "w", tuple(weights))

    @property
    def n(self) -> int:
        """Number of weights (dimensions)."""
        return len(self.w)

    def best_action(self, n_actions: int) -> int:
        """
        Choose the action with the highest cumulative weight.
        Ties broken by first occurrence.
        """
        # Each action gets the sum of weights pointing to it
        # Simple mapping: action i gets weight w[i % n]
        scores = [0.0] * n_actions
        for i, wt in enumerate(self.w):
            action = i % n_actions
            scores[action] += wt
        return max(range(n_actions), key=lambda a: scores[a])

    def choose(self, values: Sequence[float]) -> float:
        """
        Evaluate this strategy against a value vector.
        Positive weights select, negative weights avoid, zero is neutral.
        """
        total = 0.0
        for wt, val in zip(self.w, values):
            total += wt * val
        return total

    def mutate(self, p: float = 0.3) -> Strategy:
        """Mutate each weight with probability p, randomly flipping to another ternary value."""
        new_w = []
        for wt in self.w:
            if random.random() < p:
                options = [-1, 0, 1]
                options.remove(wt)
                new_w.append(random.choice(options))
            else:
                new_w.append(wt)
        return Strategy(new_w)

    @classmethod
    def random(cls, n: int = 4) -> Strategy:
        """Generate a random strategy with n weights."""
        return cls([random.choice([-1, 0, 1]) for _ in range(n)])

    def hamming(self, other: Strategy) -> int:
        """Hamming distance to another strategy."""
        return sum(a != b for a, b in zip(self.w, other.w))

    def __repr__(self) -> str:
        return f"Strategy(w={list(self.w)})"

    def __str__(self) -> str:
        return str(list(self.w))


class Environment:
    """
    An evaluation environment — a decision problem that scores strategies.

    Subclass and implement ``score(strategy) -> float``.

    >>> class CoinFlip(Environment):
    ...     def score(self, s: Strategy) -> float:
    ...         return sum(1 for w in s.w if w == 1) / len(s.w)
    >>> env = CoinFlip(name="coin")
    >>> env.score(Strategy([1, 1, -1, 0]))
    0.5
    """

    def __init__(self, name: str = "env") -> None:
        self.name = name

    def score(self, strategy: Strategy) -> float:
        """Evaluate a strategy. Override in subclasses."""
        raise NotImplementedError

    def score_stochastic(self, strategy: Strategy, rounds: int = 50) -> float:
        """Score by averaging over multiple noisy rounds."""
        total = 0.0
        for _ in range(rounds):
            total += self.score(strategy)
        return total / rounds

    @staticmethod
    def payoff_matrix(matrix: Sequence[Sequence[float]], name: str = "payoff") -> PayoffEnvironment:
        """
        Create an environment from a payoff matrix.

        matrix[i][j] = payoff when strategy's action mapping selects action i,
        and the environment state is j.

        >>> env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
        """
        return PayoffEnvironment(matrix, name)


@dataclass
class PayoffEnvironment(Environment):
    """
    Environment defined by a payoff matrix.

    Each strategy weight maps to an action dimension. The strategy's weighted
    choice selects a row; the environment picks a column (uniformly at random
    or based on weights).
    """
    matrix: list[list[float]] = field(default_factory=list)

    def __init__(self, matrix: Sequence[Sequence[float]], name: str = "payoff") -> None:
        super().__init__(name=name)
        self.matrix = [list(row) for row in matrix]

    def score(self, strategy: Strategy) -> float:
        """Score strategy against random environment states."""
        if not self.matrix:
            return 0.0
        n_states = len(self.matrix[0])
        n_actions = len(self.matrix)

        # Strategy picks action based on weights
        action = strategy.best_action(n_actions)
        action = min(action, n_actions - 1)

        # Environment picks random state
        state = random.randint(0, n_states - 1)
        return self.matrix[action][state]

    def score_deterministic(self, strategy: Strategy) -> list[float]:
        """Score against ALL environment states (no randomness)."""
        n_actions = len(self.matrix)
        action = strategy.best_action(n_actions)
        action = min(action, n_actions - 1)
        return self.matrix[action][:]


@dataclass(frozen=True, slots=True)
class RankedStrategy:
    """A strategy with its fitness score in an environment."""
    strategy: Strategy
    fitness: float
    rank: int

    def __repr__(self) -> str:
        return f"#{self.rank} {self.strategy} → {self.fitness:.4f}"


def exhaustive(
    env: Environment,
    n_weights: int = 4,
    top_k: int | None = None,
    rounds: int = 50,
) -> list[RankedStrategy]:
    """
    Enumerate ALL 3^n_weights strategies, score them, and return ranked.

    This is the killer function. For n_weights=4, that's 81 strategies.
    For n_weights=6, that's 729. For n_weights=8, that's 6,561.
    All enumerable. No search. Just evaluation.

    >>> env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
    >>> results = exhaustive(env, top_k=3)
    >>> len(results)
    3

    Args:
        env: The environment to evaluate against.
        n_weights: Number of ternary dimensions (default 4 = 81 strategies).
        top_k: Return only top K strategies (None = all).
        rounds: Stochastic rounds per evaluation (default 50).

    Returns:
        List of RankedStrategy, sorted best-first.
    """
    total = 3 ** n_weights
    results: list[RankedStrategy] = []

    for i in range(total):
        # Decode i to ternary weights
        w = []
        val = i
        for _ in range(n_weights):
            w.append(val % 3 - 1)  # 0→-1, 1→0, 2→+1
            val //= 3

        strategy = Strategy(w)
        fitness = env.score_stochastic(strategy, rounds=rounds)
        results.append(RankedStrategy(strategy=strategy, fitness=fitness, rank=0))

    # Sort by fitness descending
    results.sort(key=lambda r: r.fitness, reverse=True)

    # Assign ranks
    for rank, r in enumerate(results, 1):
        object.__setattr__(r, "rank", rank)

    if top_k is not None:
        return results[:top_k]
    return results


def evolve(
    population: list[Strategy],
    env: Environment,
    generations: int = 10,
    survival_rate: float = 0.5,
    mutation_rate: float = 0.3,
    rounds: int = 50,
) -> list[Strategy]:
    """
    Run evolutionary selection on a population.

    Each generation:
    1. Score all agents
    2. Keep top `survival_rate` fraction
    3. Create children by mutating survivors
    4. Merge parents + children

    Returns the final population.
    """
    pop = list(population)

    for _ in range(generations):
        # Score and sort
        scored = [(s, env.score_stochastic(s, rounds=rounds)) for s in pop]
        scored.sort(key=lambda x: x[1], reverse=True)

        # Keep top fraction
        keep = max(1, int(len(scored) * survival_rate))
        survivors = [s for s, _ in scored[:keep]]

        # Create children
        children = [s.mutate(p=mutation_rate) for s in survivors]

        pop = survivors + children

    return pop


def pareto(
    strategies: list[Strategy],
    envs: list[Environment],
    rounds: int = 50,
) -> list[tuple[Strategy, list[float]]]:
    """
    Find Pareto-optimal strategies across multiple environments.

    Returns list of (strategy, fitness_vector) for strategies on the frontier.
    A strategy is Pareto-optimal if no other strategy is >= it on ALL environments
    and > on at least one.
    """
    if len(envs) < 2:
        raise ValueError("Need at least 2 environments for Pareto analysis")

    # Build fitness vectors
    vectors: list[tuple[Strategy, list[float]]] = []
    for s in strategies:
        fits = [env.score_stochastic(s, rounds=rounds) for env in envs]
        vectors.append((s, fits))

    # Find non-dominated
    frontier: list[tuple[Strategy, list[float]]] = []
    for i, (si, vi) in enumerate(vectors):
        dominated = False
        for j, (sj, vj) in enumerate(vectors):
            if i == j:
                continue
            # sj dominates si if sj >= si on all dims and > on at least one
            all_ge = all(vj[k] >= vi[k] for k in range(len(vi)))
            one_gt = any(vj[k] > vi[k] for k in range(len(vi)))
            if all_ge and one_gt:
                dominated = True
                break
        if not dominated:
            frontier.append((si, vi))

    return frontier


def species(
    strategies: list[Strategy],
    threshold: int = 1,
) -> list[list[int]]:
    """
    Cluster strategies into species by Hamming distance.

    Args:
        strategies: List of strategies to cluster.
        threshold: Max Hamming distance for same species (default 1 = identical).

    Returns:
        List of species, each a list of indices into the input list.
    """
    clusters: list[list[int]] = []

    for idx, s in enumerate(strategies):
        found = -1
        for ci, cluster in enumerate(clusters):
            rep = strategies[cluster[0]]
            if s.hamming(rep) <= threshold:
                found = ci
                break
        if found >= 0:
            clusters[found].append(idx)
        else:
            clusters.append([idx])

    # Sort by size descending
    clusters.sort(key=len, reverse=True)
    return clusters


def correlation_matrix(
    strategies: list[Strategy],
    envs: list[Environment],
    rounds: int = 50,
) -> list[list[float]]:
    """
    Compute Pearson correlation matrix between environments.

    Returns n_envs × n_envs matrix of correlations.
    """
    import math

    n = len(envs)
    # Build fitness matrix: envs × strategies
    fits: list[list[float]] = []
    for env in envs:
        row = [env.score_stochastic(s, rounds=rounds) for s in strategies]
        fits.append(row)

    def pearson(x: list[float], y: list[float]) -> float:
        m = len(x)
        if m < 2:
            return 0.0
        mx = sum(x) / m
        my = sum(y) / m
        num = sum((a - mx) * (b - my) for a, b in zip(x, y))
        dx = sum((a - mx) ** 2 for a in x)
        dy = sum((b - my) ** 2 for b in y)
        denom = math.sqrt(dx * dy)
        return num / denom if denom > 0 else 0.0

    return [[pearson(fits[i], fits[j]) for j in range(n)] for i in range(n)]


def all_strategies(n: int = 4) -> list[Strategy]:
    """Generate all 3^n ternary strategies."""
    return [Strategy(w) for w in itertools.product((-1, 0, 1), repeat=n)]
