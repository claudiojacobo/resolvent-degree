"""Check the computations in "Improved upper bounds on H(6) and H(7)" (C. Gomez-Gonzales).

    python3 verify/verify_hamilton_6_7.py

The only bound on RD(n) used as input is that of Reichstein and Scavia, RD(n) <= n - 2 - floor(sqrt(n - 2)), together with the classical RD(n) <= n - 5 for n >= 9 (rd.hamilton.RS2026).

For r = 6 (n = 16, 17) and r = 7 (n = 22, ..., 26) the script checks the hypotheses of the lemma:

  (a)  RD(m) <= n - r for all m < n;
  (b)  f_0^{n-r}(1,...,1) <= n - 1 for the type with one form in each degree 1, ..., k, for every k <= r - 2 with k^2 - k > n - r;

and that n > r(r-1)/2, which is what the case k = r - 1 needs. For (b) it follows the chain of obliterations written in the paper, checking at each step that the obliterated forms are present and that RD of the product of their degrees is at most the given level. It searches all chains of obliterations, then reports the least bound any chain gives.

Notation of [GG2025]:
    * a type m = (m_1, ..., m_e) means m_d forms of degree d;
    * f_0(m + a e_1) = f_0(m) + a;
    * and obliterating a <= m, allowed when RD(2^{a_2} ... e^{a_e}) <= level, gives f_0(m) <= f_0((m - a)^{|a|}) + |a|.
"""
import os, sys, itertools
from functools import lru_cache
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rd.hamilton import RS2026 as R
from rd.obliteration import shift, trim, degree_product

# The chains described in the paper
CHAINS = {
    4: [(0, 0, 1, 1), (0, 1)],                 # degrees 3*4 = 12, then 2
    5: [(0, 0, 0, 1, 1), (0, 0, 1), (0, 3)],   # degrees 4*5 = 20, then 3, then 2^3 = 8
}


def follow(k, level, chain, verbose=True):
    """The bound on f_0^level(1_k) given by the chain; raises AssertionError if a step is not allowed."""
    m, total, steps = (1,) * k, 0, []

    def strip(m, total): # linear forms: f_0(m + a e_1) = f_0(m) + a
        if m and m[0]:
            steps.append(f"{m[0]} linear form(s): +{m[0]}")
            total += m[0]; m = (0,) + tuple(m[1:])
        return trim(m), total

    m, total = strip(m, total)

    for a in chain:
        a = tuple(a) + (0,) * (len(m) - len(a))
        j, D = sum(a), degree_product(a)

        assert len(a) == len(m) and all(x <= y for x, y in zip(a, m)), f"{a} is not <= {m}"
        assert j >= 1 and a[0] == 0
        assert R(D) <= level, f"RD({D}) <= {R(D)} exceeds the level {level}"

        new = trim(shift(tuple(y - x for x, y in zip(a, m)), j))
        steps.append(f"obliterate a={trim(a)} from m={m}: degree {D}, RD({D}) <= {R(D)} <= {level}; +{j}, new type {new}")
        m, total = strip(new, total + j)

    assert m == (), f"forms left over: {m}"
    if verbose:
        for s in steps: print("        " + s)

    return total


def least(k, level, cap):
    """The least bound on f_0^level(1_k) over all chains of obliterations, or None if above cap."""
    @lru_cache(maxsize=None)
    def ok(m, b):
        m = trim(m)
        if not m: return b >= 0
        b -= m[0]; m = trim((0,) + m[1:])
        if sum(m) > b: return False # f_0(m) >= |m|
        if not m: return True
        for a in itertools.product(range(1), *[range(c + 1) for c in m[1:]]):
            j = sum(a)
            if j == 0 or j > b or R(degree_product(a)) > level: continue
            if ok(shift(tuple(x - y for x, y in zip(m, a)), j), b - j): return True
        return False
    return next((b for b in range(k, cap + 1) if ok((1,) * k, b)), None)


def check(n, r):
    level, good = n - r, True
    print(f"n = {n}, r = {r}, level {level}")
    a = all(R(m) <= level for m in range(1, n))
    print(f"  {'OK  ' if a else 'FAIL'} (a) RD(m) <= {level} for all m < {n}   [RD({n-1}) <= {R(n-1)}]")
    c3 = n > r * (r - 1) // 2
    print(f"  {'OK  ' if c3 else 'FAIL'} k = {r-1}: n > r(r-1)/2 = {r*(r-1)//2}")
    good = a and c3
    for k in range(1, r - 1):
        if k * k - k <= level:
            continue # truncated Tschirnhaus transformation, nothing to check
        print(f"  (b) k = {k}: k^2 - k = {k*k-k} > {level}")
        try:
            bound = follow(k, level, CHAINS[k])
            ok = bound <= n - 1
            print(f"  {'OK  ' if ok else 'FAIL'}     chain of the paper: f_0^{level}{(1,)*k} <= {bound} <= {n-1}")
        except (AssertionError, KeyError) as e:
            ok = False
            print(f"  FAIL     chain of the paper: {e!r}")
        print(f"           least bound over all chains: {least(k, level, n - 1)}\n")
        good = good and ok
    return good


if __name__ == "__main__":
    results = [check(n, 6) for n in (16, 17)] + [check(n, 7) for n in range(22, 27)]
    print("all checks passed" if all(results) else "SOME CHECKS FAILED")
    sys.exit(0 if all(results) else 1)
