"""
SuperInstance — Exhaustive ternary strategy search.

Every decision problem has at most 3^N possible strategies when agents use
ternary weights {-1, 0, +1} = {avoid, unknown, choose}. For N=4, that's 81 —
small enough to enumerate EVERY strategy and rank them in milliseconds.

This is =EXHAUSTIVE() from the spreadsheet, but as a Python library.

>>> from superinstance import exhaustive, Strategy, Environment
>>> env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
>>> results = exhaustive(env, top_k=5)
>>> results[0]
Strategy(w=[1, 1, -1, 0], fitness=0.82)
"""

from superinstance.core import (
    Strategy,
    Environment,
    exhaustive,
    evolve,
    pareto,
    species,
    correlation_matrix,
    all_strategies,
    RankedStrategy,
    PayoffEnvironment,
)
from superinstance.environments import (
    PrisonersDilemma,
    StagHunt,
    MatchingPennies,
    RandomEnvironment,
    MarketEnvironment,
)

__version__ = "0.1.2"
__all__ = [
    "Strategy",
    "Environment",
    "exhaustive",
    "evolve",
    "pareto",
    "species",
    "correlation_matrix",
    "all_strategies",
    "RankedStrategy",
    "PayoffEnvironment",
    "PrisonersDilemma",
    "StagHunt",
    "MatchingPennies",
    "RandomEnvironment",
    "MarketEnvironment",
]
