"""
Bounds on f^l_j(m) by Sylvester obliteration, following GG2025, Sections 3--4 and Appendix A.

Conventions
-----------
A *type* m = (m_1, ..., m_n) is a tuple with m_d = number of forms of degree d (so m[0] counts linear forms; this differs from the GG2025 script, which drops linear forms). The level l is the class RD^{<= l}; R is a bound on resolvent degree (a HamiltonTable).

The recursion (GG2025, Corollary "Obliterating m by a") is

    f_0(m) <= f_0( (m - a)^{|a|} ) + |a|        whenever R(2^{a_2} ... n^{a_n}) <= l,

built from the two obliteration lemmas

    f_0(m) <= f_{|a|}(m - a)                      (points from planes)
    f_j(m) <= f_0(m^j) + j                        (planes from points)

with base cases f_j(0) = j and f_j(m + a e_1) = f_j(m) + a (linear forms are free). The obliteration vector a is chosen by the top-down greedy rule of GG2025, eq. (obliteration_strategy); the closed form for two-entry types (GG2025, Prop. A.?) short-circuits the recursion once only linear forms and quadrics remain.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from math import comb
from typing import Callable, Optional

from .hamilton import HamiltonTable, PRE_GG2025

Type = tuple[int, ...]

# ---------------------------------------------------------------------------
# Combinatorics of types
# ---------------------------------------------------------------------------

def trim(m) -> Type:
    """Drop trailing zeros (forms of degree n with m_n = 0)."""
    m = list(m)
    while m and m[-1] == 0:
        m.pop()
    return tuple(m)


def shift(m, j: int) -> Type:
    """m^j: the type of the polar model F_Lambda(j, X)^red along a j-plane.

    (m^j)_d = sum_{i >= d} C(j + i - d - 1, i - d) m_i    (GG2025, Lemma j-endomorphism)
    """
    m = tuple(m)
    n = len(m)
    return tuple(
        sum(comb(j + i - d - 1, i - d) * m[i - 1] for i in range(d, n + 1))
        for d in range(1, n + 1)
    )


def size(m) -> int:
    """|m| = total number of forms."""
    return sum(m)


def degree_product(a) -> int:
    """2^{a_2} 3^{a_3} ... n^{a_n}: the degree of the obliterated sub-intersection."""
    p = 1
    for d, count in enumerate(a, start=1):
        p *= d ** count
    return p


# ---------------------------------------------------------------------------
# Greedy obliteration (GG2025, Algorithm 1)
# ---------------------------------------------------------------------------

def greedy_obliteration(m, level: int, R: HamiltonTable) -> Type:
    """Largest valid a <= m in the top-down greedy order.

    Starting from the highest degree, take forms one at a time while the product of degrees P satisfies R(P) <= level; as soon as a degree cannot be exhausted, stop (never obliterate a lower-degree form while a higher-degree one remains). Linear forms are never taken (they are free).
    """
    m = tuple(m)
    a = [0] * len(m)
    P = 1
    for idx in range(len(m) - 1, 0, -1): # degrees n, n-1, ..., 2
        d = idx + 1
        while a[idx] < m[idx] and R(P * d) <= level:
            a[idx] += 1
            P *= d
        if a[idx] < m[idx]:
            break
    return tuple(a)


def quadrics_closed_form(m1: int, m2: int, level: int, R: HamiltonTable) -> tuple[int, int]:
    """f_0^l(m1, m2) <= m1 + C(q,2) b^2 + q b (r+1) + r, with m2 = q b + r, 0 <= r < b,
    where b = max{ b : R(2^b) <= level }  (GG2025, Prop. A.?).

    Returns (bound, 2^b), the latter being the largest degree product used.
    """
    b, P = 0, 1
    while R(2 * P) <= level:
        P *= 2
        b += 1
    if m2 == 0:
        return m1, 1
    if b == 0:
        raise ValueError(f"R(2) = {R(2)} > level = {level}: cannot obliterate a quadric")
    q, r = divmod(m2, b)
    return m1 + comb(q, 2) * b * b + q * b * (r + 1) + r, P


# ---------------------------------------------------------------------------
# The recursion
# ---------------------------------------------------------------------------

@dataclass
class Result:
    bound: int                       # the bound on f^l_j(m)
    steps: int                       # applications of the obliteration corollary
    max_product: int                 # largest 2^{a_2}...n^{a_n} obliterated (Appendix A: next critical level is R(max_product) - 1)
    quadric_shortcut_used: bool
    chain: list[str] = field(default_factory=list)   # human-readable inequalities, if traced


def f_bound(m, level: int, j: int = 0, R: HamiltonTable = PRE_GG2025, *,
            quadric_shortcut: bool = True, max_steps: Optional[int] = None,
            trace: bool = False) -> Result:
    """Greedy (iterative) upper bound on f^level_j(m).

    Raises ValueError if the top degree n has R(n) > level (then no form of degree n can ever be obliterated and the recursion does not terminate).
    """
    m = trim(m)
    chain: list[str] = []
    N = 0                     # accumulated "+ j" terms and freed linear forms
    steps = 0
    max_P = 1
    shortcut = False

    def log(s):
        if trace:
            chain.append(s)

    while True:
        if not m or size(m) == 0:
            break
        n = len(m)
        if R(n) > level:
            raise ValueError(f"R({n}) = {R(n)} > level {level}: forms of degree {n} cannot be obliterated")

        if j > 0: # planes from points
            m = shift(m, j)
            N += j
            log(f"<= f_0({m}) + {N}")
            j = 0
            continue

        # j == 0: free the linear forms
        if m[0] > 0:
            N += m[0]
            m = (0,) + m[1:]
            log(f"<= f_0({m}) + {N}")
            m = trim(m)
            continue

        if quadric_shortcut and n == 2: # only quadrics (and no linear forms) remain
            q, P = quadrics_closed_form(0, m[1], level, R)
            max_P = max(max_P, P)
            N += q
            shortcut = True
            log(f"<= {N}   [closed form for {m[1]} quadrics]")
            m = ()
            break

        a = greedy_obliteration(m, level, R) # points from planes
        if size(a) == 0: # cannot happen when R(n) <= level
            raise RuntimeError(f"no valid obliteration of {m} at level {level}")
        steps += 1
        if max_steps is not None and steps > max_steps:
            raise RuntimeError(f"exceeded {max_steps} steps at f_0({m}) + {N}")
        max_P = max(max_P, degree_product(a))
        m = trim(tuple(x - y for x, y in zip(m, a)))
        j = size(a)
        log(f"<= f_{j}({m}) + {N}   [a = {a}]")

    return Result(bound=N + j, steps=steps, max_product=max_P,
                  quadric_shortcut_used=shortcut, chain=chain)


# ---------------------------------------------------------------------------
# Sharpening Hamilton functions (GG2025, Theorem "sharpening_bound_on_RD")
# ---------------------------------------------------------------------------

def tschirnhaus_bound(r: int, level: int, R: HamiltonTable = PRE_GG2025, **kw) -> tuple[int, Result]:
    """H(r) <= max( f_0^level(1,...,1) + 1, level + r ) with r-1 linear forms."""
    res = f_bound((1,) * (r - 1), level, 0, R, **kw)
    return max(res.bound + 1, level + r), res


def sharpen(r: int, R: HamiltonTable = PRE_GG2025, *, start_level: Optional[int] = None,
            max_steps: Optional[int] = None, verbose: bool = False) -> tuple[int, list[tuple[int, int, int]]]:
    """Search levels downward from H_R(r) - r using the critical-value trick of GG2025, Appendix A.2: after a run with largest obliterated product P, the next level at which the greedy choices can change is R(P) - 1.

    Returns (best bound on H(r), history of (level tried, lowest level with the same run, f-bound, max_product, bound)).
    """
    level = (R.H(r) - r) if start_level is None else start_level
    best = R.H(r)
    history = []
    while level >= 1:
        try:
            bound, res = tschirnhaus_bound(r, level, R, max_steps=max_steps)
        except (RuntimeError, ValueError) as e:
            if verbose:
                print(f"level {level}: stopped ({e})")
            break
        # The same greedy run is valid at every level >= R(max_product), so the
        # best bound it yields is attained at the lowest such level.
        lowest = max(1, R(res.max_product))
        bound = max(res.bound + 1, lowest + r)
        history.append((level, lowest, res.bound, res.max_product, bound))
        if verbose:
            print(f"levels [{lowest}, {level}]: f <= {res.bound}, max product {res.max_product}, "
                  f"H({r}) <= {bound}, steps {res.steps}")
        best = min(best, bound)
        if res.bound + 1 >= lowest + r: # lowering the level can no longer help
            break
        level = lowest - 1
    return best, history
