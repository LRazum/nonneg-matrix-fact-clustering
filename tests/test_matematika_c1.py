"""Numeričke provjere tvrdnji iz poglavlja niti C (C1): model, struktura problema, jamstva.

Tvrdnje su izvedene u seminaru (Overleaf, 005/011/013) i u ``docs/research/skripta-gitara``.
Provjere su neovisne o implementaciji osim gdje je navedeno da koriste ``gitara.nmf.fit``.
Sjemena su fiksna; tolerancije su imenovane uz svaku provjeru.
"""
import math
import unittest

import numpy as np

from gitara import nmf


def kl(a, v):
    """Generalizirana KL divergencija D(a || v), neovisno o gitara.nmf (0 log 0 = 0)."""
    a, v = np.asarray(a, float), np.asarray(v, float)
    pos = a > 0
    return float(np.sum(a[pos] * np.log(a[pos] / v[pos])) - a.sum() + v.sum())


def hessian(f, x, h=1e-4):
    """Središnje konačne razlike. Pogreška odsijecanja je reda h^2 (oko 1e-8 uz h=1e-4), a
    pogreška zaokruživanja reda eps/h^2 (također oko 1e-8); h=1e-5 dao bi oko 1e-6 zbog zaokruživanja."""
    x = np.asarray(x, float)
    n = len(x)
    out = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            ei, ej = np.eye(n)[i] * h, np.eye(n)[j] * h
            out[i, j] = (f(x + ei + ej) - f(x + ei - ej) - f(x - ei + ej) + f(x - ei - ej)) / (4 * h * h)
    return out


def multiplicative_h(Ws, a, h):
    """Jedan korak Lee-Seungovog pravila za h uz fiksni W (KL)."""
    return h * (Ws.T @ (a / (Ws @ h))) / Ws.T.sum(axis=1)


class NonConvexityTests(unittest.TestCase):
    def test_frobenius_scalar_determinant_formula_and_indefiniteness(self) -> None:
        f = lambda x: 0.5 * (1 - x[0] * x[1]) ** 2
        for w, h in [(0.1, 0.1), (0.3, 0.2), (0.5, 0.5)]:
            predicted = (1 - w * h) * (3 * w * h - 1)
            self.assertAlmostEqual(np.linalg.det(hessian(f, [w, h])), predicted, delta=1e-6)
        self.assertLess(np.linalg.eigvalsh(hessian(f, [0.1, 0.1])).min(), 0)

    def test_kl_scalar_determinant_and_hyperbola_of_minimizers(self) -> None:
        f = lambda x: -math.log(x[0]) - math.log(x[1]) - 1 + x[0] * x[1]
        for w, h in [(2.0, 2.0), (3.0, 1.5)]:
            det = np.linalg.det(hessian(f, [w, h]))
            self.assertAlmostEqual(det, 1 / (w * h) ** 2 - 1, delta=1e-4)
            self.assertLess(det, 0)
        self.assertAlmostEqual(f([2, 0.5]), 0.0, delta=1e-12)
        self.assertAlmostEqual(f([1, 1]), 0.0, delta=1e-12)

    def test_origin_is_stationary_but_not_a_local_minimum(self) -> None:
        g = lambda x: 0.5 * (1 - x[0] * x[1]) ** 2
        e = 1e-6
        grad = [(g([e, 0]) - g([-e, 0])) / (2 * e), (g([0, e]) - g([0, -e])) / (2 * e)]
        np.testing.assert_allclose(grad, 0, atol=1e-6)
        self.assertEqual(g([0, 0]), 0.5)
        for eps in (0.1, 0.01):
            self.assertLess(g([eps, eps]), 0.5)


class NonuniquenessTests(unittest.TestCase):
    def test_non_monomial_alternative_factorization(self) -> None:
        A = np.array([[1.0, 1.0], [1.0, 2.0]])
        I = np.eye(2)
        np.testing.assert_allclose(I @ A, A)
        np.testing.assert_allclose(A @ I, A)
        self.assertTrue((A >= 0).all())
        # I A = A I = A, a A nije monomijalna (više od jedne nenulte u retku): nije skaliranje/permutacija
        self.assertGreater(np.count_nonzero(A), 2)

    def test_column_normalization_keeps_product_and_column_mass(self) -> None:
        rng = np.random.default_rng(0)
        W, H = rng.uniform(0.1, 2, (6, 3)), rng.uniform(0.1, 2, (3, 8))
        s = W.sum(axis=0)
        Wn, Hn = W / s, s[:, None] * H
        np.testing.assert_allclose(Wn @ Hn, W @ H, rtol=1e-12)
        np.testing.assert_allclose(Wn.sum(axis=0), 1, rtol=1e-12)
        np.testing.assert_allclose(Hn.sum(axis=0), (W @ H).sum(axis=0), rtol=1e-12)


class SvdTests(unittest.TestCase):
    def setUp(self) -> None:
        self.A = np.random.default_rng(1).uniform(0.1, 1, (8, 6))

    def test_positive_matrix_has_positive_first_and_mixed_other_singular_vectors(self) -> None:
        U, _, _ = np.linalg.svd(self.A)
        u1 = U[:, 0] * np.sign(U[:, 0].sum())
        self.assertTrue((u1 > 0).all())
        for i in range(1, 6):  # ortogonalnost na pozitivan u1 prisiljava oba predznaka
            self.assertLess(U[:, i].min(), 0)
            self.assertGreater(U[:, i].max(), 0)

    def test_truncated_svd_is_not_worse_than_nmf_in_frobenius(self) -> None:
        """Eckart-Young: najbolja aproksimacija ranga 2 nije lošija od ijedne nenegativne."""
        rng = np.random.default_rng(2)
        U, S, Vt = np.linalg.svd(self.A)
        svd_error = np.linalg.norm(self.A - (U[:, :2] * S[:2]) @ Vt[:2])
        fit = nmf.fit([self.A], rng.uniform(0.5, 1.5, (8, 2)), [rng.uniform(0.5, 1.5, (2, 6))],
                      objective="frobenius", max_iter=500, tol=0)
        nmf_error = np.linalg.norm(self.A - fit.W @ fit.Hs[0])
        self.assertLessEqual(svd_error, nmf_error + 1e-12)


class ConvexityInHTests(unittest.TestCase):
    def test_kl_and_frobenius_midpoint_convexity_for_fixed_w(self) -> None:
        rng = np.random.default_rng(3)
        W = rng.uniform(0.1, 1, (7, 3))
        a = rng.uniform(0.0, 2, 7)
        a[2] = 0.0  # nulta stavka podataka je dopuštena
        for _ in range(2000):
            h1, h2 = rng.uniform(0.01, 3, 3), rng.uniform(0.01, 3, 3)
            self.assertLessEqual(kl(a, W @ ((h1 + h2) / 2)), 0.5 * (kl(a, W @ h1) + kl(a, W @ h2)) + 1e-10)
        fro = lambda h: 0.5 * np.sum((a - W @ h) ** 2)
        for _ in range(500):
            h1, h2 = rng.uniform(0, 3, 3), rng.uniform(0, 3, 3)
            self.assertLessEqual(fro((h1 + h2) / 2), 0.5 * (fro(h1) + fro(h2)) + 1e-10)


class WorkedExampleTests(unittest.TestCase):
    """Razrađeni primjeri iz skripta-gitara (pr:iteracije, pr:zapinjanje)."""

    Ws = np.array([[1.0, 1.0], [1.0, 0.0]])
    a = np.array([2.0, 1.0])

    def test_iteration_table(self) -> None:
        h, values, hs = np.array([1.0, 0.2]), [], []
        for _ in range(4):
            hs.append(h.copy())
            values.append(kl(self.a, self.Ws @ h))
            h = multiplicative_h(self.Ws, self.a, h)
        np.testing.assert_allclose(values, [0.2217, 0.0770, 0.0627, 0.0491], atol=5e-5)
        np.testing.assert_allclose(hs[1], [4 / 3, 1 / 3], rtol=1e-12)
        for h in hs[1:]:  # od t=1 je zbroj (W h)_i jednak zbroju a_i
            self.assertAlmostEqual((self.Ws @ h).sum(), self.a.sum(), delta=1e-12)

    def test_trapped_fixed_point_is_not_stationary(self) -> None:
        h1 = multiplicative_h(self.Ws, self.a, np.array([1.0, 0.0]))
        np.testing.assert_allclose(h1, [1.5, 0.0])
        np.testing.assert_allclose(multiplicative_h(self.Ws, self.a, h1), h1)
        grad = self.Ws.T @ (1 - self.a / (self.Ws @ h1))
        self.assertAlmostEqual(kl(self.a, self.Ws @ h1), math.log(32 / 27), delta=1e-12)
        self.assertAlmostEqual(grad[1], -1 / 3, delta=1e-12)
        self.assertLess(kl(self.a, self.Ws @ (h1 + [0, 0.05])), kl(self.a, self.Ws @ h1))


class MaskedNmfPropositionTests(unittest.TestCase):
    """Tvrdnje o maski, provjerene stvarnim ``gitara.nmf.fit``."""

    def setUp(self) -> None:
        rng = np.random.default_rng(4)
        self.m, self.K, self.n = 12, 3, 30
        M = rng.random((self.K + 1, self.n)) < 0.4
        M[self.K] = True  # pozadinski redak je uvijek aktivan
        Ht = np.where(M, rng.uniform(0.2, 2, M.shape), 0.0)
        self.mask = M
        self.A = rng.uniform(0.1, 1, (self.m, self.K + 1)) @ Ht
        self.W0 = rng.uniform(0.5, 1.5, (self.m, self.K + 1))

    def test_mask_zeros_persist_and_objective_does_not_increase(self) -> None:
        res = nmf.fit([self.A], self.W0, [self.mask.astype(float)], objective="kl", max_iter=100, tol=0)
        self.assertTrue((res.Hs[0][~self.mask] == 0).all())
        self.assertTrue(np.isfinite(res.objective[0]))
        self.assertLessEqual(np.max(np.diff(res.objective)), 1e-9 * res.objective[0])

    def test_frame_with_energy_and_no_active_pitch_has_infinite_kl(self) -> None:
        M = self.mask.copy()
        M[self.K] = False
        M[:, 4] = False
        self.assertEqual(nmf.kl_divergence(self.A, self.W0 @ M.astype(float)), np.inf)


class WinnersCurseTests(unittest.TestCase):
    def test_expected_max_exceeds_max_of_expectations(self) -> None:
        sims = np.random.default_rng(5).normal(0.7, 0.05, (20000, 40))
        self.assertGreater(sims.max(axis=1).mean(), sims.mean(axis=0).max())


if __name__ == "__main__":
    unittest.main()
