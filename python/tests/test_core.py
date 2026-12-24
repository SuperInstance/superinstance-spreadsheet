"""Tests for superinstance core engine."""
import random
from superinstance import (
    Strategy, Environment, exhaustive, evolve, pareto, species,
    correlation_matrix, PrisonersDilemma, StagHunt, RandomEnvironment,
)

def test_strategy_construction():
    s = Strategy([1, -1, 0, 1])
    assert s.w == (1, -1, 0, 1)
    assert s.n == 4

def test_strategy_invalid_weight():
    try:
        Strategy([1, 2, 0])
        assert False, "Should raise ValueError"
    except ValueError:
        pass

def test_strategy_best_action():
    s = Strategy([1, 1, -1, 0])
    assert s.best_action(4) == 0

def test_strategy_choose():
    s = Strategy([1, -1, 0, 1])
    val = s.choose([10.0, 5.0, 3.0, 8.0])
    assert val == 10.0 - 5.0 + 0.0 + 8.0

def test_strategy_mutate():
    random.seed(42)
    s = Strategy([1, 1, 1, 1])
    child = s.mutate(p=1.0)
    assert child.w != s.w

def test_strategy_hamming():
    a = Strategy([1, 1, 1, 1])
    b = Strategy([1, -1, 0, 1])
    assert a.hamming(b) == 2

def test_strategy_random():
    random.seed(42)
    s = Strategy.random(4)
    assert s.n == 4
    assert all(w in (-1, 0, 1) for w in s.w)

def test_strategy_equality():
    a = Strategy([1, -1, 0, 1])
    b = Strategy([1, -1, 0, 1])
    assert a == b

def test_payoff_environment():
    env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
    assert env.name == "payoff"

def test_exhaustive_returns_all():
    env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
    results = exhaustive(env, n_weights=4, rounds=10)
    assert len(results) == 81

def test_exhaustive_top_k():
    env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
    results = exhaustive(env, n_weights=4, top_k=5, rounds=10)
    assert len(results) == 5

def test_exhaustive_ranked():
    env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
    results = exhaustive(env, n_weights=4, rounds=50)
    assert results[0].rank == 1
    for i in range(len(results) - 1):
        assert results[i].fitness >= results[i + 1].fitness

def test_evolve():
    random.seed(42)
    env = Environment.payoff_matrix([[3, 0], [5, 1], [0, 6], [2, 4]])
    pop = [Strategy.random(4) for _ in range(20)]
    final = evolve(pop, env, generations=5)
    assert len(final) > 0

def test_pareto():
    env1 = RandomEnvironment(n=4, seed=1)
    env2 = RandomEnvironment(n=4, seed=2)
    strategies = [Strategy.random(4) for _ in range(20)]
    frontier = pareto(strategies, [env1, env2], rounds=10)
    assert len(frontier) > 0
    assert len(frontier) <= len(strategies)

def test_species():
    strategies = [
        Strategy([1, 1, 1, 1]),
        Strategy([1, 1, 1, 1]),
        Strategy([-1, -1, -1, -1]),
        Strategy([0, 0, 0, 0]),
    ]
    clusters = species(strategies, threshold=0)
    assert len(clusters) == 3

def test_correlation_matrix():
    env1 = RandomEnvironment(n=4, seed=1)
    env2 = RandomEnvironment(n=4, seed=2)
    strategies = [Strategy.random(4) for _ in range(15)]
    corr = correlation_matrix(strategies, [env1, env2], rounds=20)
    assert len(corr) == 2
    assert abs(corr[0][0] - 1.0) < 0.01

def test_prisoners_dilemma():
    env = PrisonersDilemma(rounds=5)
    cooperator = Strategy([1, 1, 1, 1])
    score = env.score_stochastic(cooperator, rounds=50)
    assert 0 < score < 6

def test_all_strategies():
    from superinstance.core import all_strategies
    all_s = all_strategies(3)
    assert len(all_s) == 27
