"""
Bounds on resolvent degree via Hamilton functions.

A *bound on resolvent degree* (GG2025, Definition 3.?) is a weakly increasing R : N -> N with RD(n) <= R(n) <= n and the Hamilton condition R(n+1) <= R(n)+1. Its *Hamilton function* is H_R(r) = min{ n : n - R(n) >= r }, which is used throughout the literature and what we store.

A table is given by a few explicit values plus "families" of the form H(r) = (r-1)!/d! + 1 on a range of r (Brauer-type bounds). Explicit values always take precedence over families.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from functools import lru_cache
from math import factorial

@dataclass(frozen=True)
class HamiltonTable:
    """H(r) for 1 <= r <= r_max, assembled from families then explicit values."""
    name: str
    explicit: dict[int, int]
    families: tuple[tuple[int, int, int], ...] = () # (r_lo, r_hi, d): H(r) = (r-1)!/d! + 1
    values: dict[int, int] = field(default_factory=dict, init=False, compare=False)

    def __post_init__(self):
        H = {}
        for lo, hi, d in self.families:
            for r in range(lo, hi + 1):
                H[r] = factorial(r - 1) // factorial(d) + 1
        H.update(self.explicit) # explicit wins
        object.__setattr__(self, "values", H)
        self._validate()

    def _validate(self):
        H = self.values
        rs = sorted(H)
        if rs != list(range(1, rs[-1] + 1)):
            missing = sorted(set(range(1, rs[-1] + 1)) - set(rs))
            raise ValueError(f"{self.name}: H undefined at r = {missing}")
        for r in rs[:-1]:
            if not H[r] < H[r + 1]:
                raise ValueError(f"{self.name}: H({r}) = {H[r]} is not < H({r+1}) = {H[r+1]}")
        if H[1] != 2:
            raise ValueError(f"{self.name}: expected H(1) = 2 (RD(1) = 1)")

    @property
    def r_max(self) -> int:
        return max(self.values)

    def H(self, r: int) -> int:
        return self.values[r]

    def rd_bound(self, n: int) -> int:
        """R(n) = n - r where H(r) <= n < H(r+1); R(n) = n for n < H(1) = 2."""
        n = int(n)
        H = self.values
        if n < H[1]:
            return n
        if n >= H[self.r_max]:
            return n - self.r_max
        lo, hi = 1, self.r_max - 1
        while lo < hi: # invariant: H[lo] <= n < H[hi+1]
            mid = (lo + hi + 1) // 2
            if H[mid] <= n:
                lo = mid
            else:
                hi = mid - 1
        return n - lo

    __call__ = rd_bound

    def largest_n_with_rd_at_most(self, level: int) -> int:
        """max{ n : R(n) <= level }, i.e. H(level+1) - 1 when that is defined."""
        H = self.values
        if level + 1 <= self.r_max:
            return H[level + 1] - 1
        return level + self.r_max # beyond the table, R(n) = n - r_max


# ---------------------------------------------------------------------------
# Tables. Sources: [Sut2022] = Sutherland's thesis, [HS2023] = Heberle--Sutherland, [GG2025] = Gomez-Gonzales, Special points on intersections of hypersurfaces.
# ---------------------------------------------------------------------------

_SUT2021_LARGE = {
    34: 2475934708812781843231486891102123,
    44: 8559276927975810009082900078329761155025671771554,
}

#: Best bounds available before GG2025 (the input to the computations there).
PRE_GG2025 = HamiltonTable(
    name="pre-GG2025 [Sut2022, HS2023]",
    explicit={1: 2, 2: 3, 3: 4, 4: 5, 5: 9, 6: 21, 7: 109, 8: 325,
              13: 5250199, 22: 381918437071508900, **_SUT2021_LARGE},
    families=((9, 12, 4), (14, 21, 5), (23, 33, 6), (35, 43, 7), (45, 55, 8)),
)

#: Bounds incorporating GG2025, Theorem 1.1 (= Table H_bound in its appendix).
POST_GG2025 = HamiltonTable(
    name="post-GG2025",
    explicit={1: 2, 2: 3, 3: 4, 4: 5, 5: 9, 6: 21, 7: 74, 11: 59050,
              20: 227214539745187, **_SUT2021_LARGE},
    families=((8, 10, 4), (12, 19, 5), (21, 33, 6), (35, 43, 7), (45, 55, 8)),
)



class FormulaBound:
    """A bound on RD given by a formula for R(n) rather than a finite table of H(r).

    Same interface as HamiltonTable: call it for R(n), use .H(r) for its Hamilton
    function. `small` gives R(n) below `start`; from `start` on, R(n) = formula(n).
    """
    def __init__(self, name, small, start, formula, H):
        self.name, self._small, self._start, self._formula, self._H = name, dict(small), start, formula, H
        self.r_max = 10**30 # no cap

    def H(self, r: int) -> int:
        return self._H(r)

    def rd_bound(self, n: int) -> int:
        n = int(n)
        if n < 2:
            return n
        if n < self._start:
            return self._small[n]
        return self._formula(n)

    __call__ = rd_bound

    def largest_n_with_rd_at_most(self, level: int) -> int:
        n = max(level, 1)
        while self.rd_bound(n + 1) <= level: # R is weakly increasing with unit steps
            n += max(1, (level - self.rd_bound(n + 1)))
        return n


def _rs_formula(n):
    from math import isqrt
    return min(n - 5, n - 2 - isqrt(n - 2))

#: Reichstein--Scavia, arXiv:2612.01424: RD(n) <= n - 2 - floor(sqrt(n-2)) for n >= 5,
#: together with the classical RD(n) <= n - 5 for n >= 9 (better at n = 9, 10).
#: Equivalently H(r) <= (r-2)^2 + 2 for r >= 6 and H(5) <= 9.
RS2026 = FormulaBound(
    name="RS2026",
    small={2: 1, 3: 1, 4: 1, 5: 1, 6: 2, 7: 3, 8: 4},
    start=9,
    formula=_rs_formula,
    H=lambda r: {1: 2, 2: 3, 3: 4, 4: 5, 5: 9}[r] if r <= 5 else (r - 2) ** 2 + 2,
)

#: Aliases by the paper that established them.
HS2023 = PRE_GG2025
GG2025 = POST_GG2025
#: The best bounds currently known. Change this line when a better bound appears.
BEST = RS2026

TABLES = {"HS2023": HS2023, "GG2025": GG2025, "RS2026": RS2026, "BEST": BEST}

