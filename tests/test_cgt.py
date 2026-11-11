from amazons.cgt import (
    DOWN,
    STAR,
    UP,
    ZERO,
    add,
    equal,
    ge,
    integer,
    le,
    make,
    neg,
    outcome,
)


def test_basic_values() -> None:
    assert make([], []) is ZERO
    assert integer(2) is make([integer(1)], [])
    assert equal(add(integer(2), integer(-2)), ZERO)
    assert equal(add(STAR, STAR), ZERO)
    assert equal(neg(UP), DOWN)


def test_simplest_number() -> None:
    half = make([ZERO], [integer(1)])
    assert equal(add(half, half), integer(1))
    # {-1|1} = 0 (simplest number rule)
    assert make([integer(-1)], [integer(1)]) is ZERO


def test_outcomes() -> None:
    assert outcome(ZERO) == "P"
    assert outcome(STAR) == "N"
    assert outcome(integer(1)) == "L"
    assert outcome(integer(-3)) == "R"
    assert outcome(UP) == "L"
    assert outcome(add(UP, STAR)) == "N"  # up + * is fuzzy
    assert outcome(add(UP, DOWN)) == "P"


def test_hot_and_orders() -> None:
    switch = make([integer(1)], [integer(-1)])
    assert outcome(switch) == "N"
    assert outcome(add(switch, integer(1))) == "N"  # {2|0}: Right moving first wins
    assert outcome(add(switch, integer(2))) == "L"
    assert ge(add(switch, integer(2)), ZERO) and not le(switch, ZERO)
    # up < 1/n for all n: up is infinitesimal
    assert le(UP, make([ZERO], [integer(1)]))
    assert ge(UP, ZERO) and not le(UP, ZERO)


def test_reversible_and_dominated_options() -> None:
    # {1,2|} = 3 is wrong; the dominated 1 vanishes: {1,2|} = {2|} = 3
    assert make([integer(1), integer(2)], []) is integer(3)
    # up-star = {0,*|0}
    assert equal(make([ZERO, STAR], [ZERO]), add(UP, STAR))
