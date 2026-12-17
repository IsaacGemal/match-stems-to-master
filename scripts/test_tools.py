"""Offline smoke tests. All audio generated in a temporary directory."""

import tempfile, unittest
from pathlib import Path
import numpy as np
import soundfile as sf
from align import align
from compare import compare, metrics, stats, bandpower, tonal, null_energy, null_report
from measure import swaps, meter


class Tests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.r = 44100
        self.y = np.random.default_rng(10).normal(0, 0.05, (3 * self.r, 2))

    def wav(self, name, a):
        p = self.root / (name + ".wav")
        sf.write(p, a, self.r, subtype="FLOAT")
        return p

    def test_null(self):
        y = self.y[:44231]
        energy = np.sum(y ** 2)
        for n in (512, 2048, 8192):
            for scale, share in [(1, None), (-1, 1), (0.5, 0), (0, 0)]:
                m = null_report([null_energy(y, scale * y, n)], energy)
                self.assertAlmostEqual(m["phase_share"], share)
                if scale == 1:
                    self.assertIsNone(m["relative_db"])
                else:
                    self.assertAlmostEqual(m["relative_db"], 20 * np.log10(abs(1-scale)))
            m = null_report([null_energy(y, np.roll(y, 1, axis=0), n)], energy)
            self.assertGreater(m["phase_share"], 0.99)

    def test_delay(self):
        p = self.wav("mix", self.y)
        for d in [-431, 500]:
            q = self.wav("ref", np.roll(self.y * 0.6, d, axis=0))
            self.assertEqual(align(q, p, 1)["reference_lag_samples"], d)
        self.assertIsNone(
            align(self.wav("zero", self.y * 0), p, 1)["reference_lag_samples"]
        )

    def test_edge_and_minimum(self):
        a = self.y[:44100].copy()
        a[:-1] = 0
        m = metrics([stats(a, a, self.r)])
        self.assertIsNone(m["fft_512"])
        self.assertEqual(m["samples"]["raw_error_power"], 0)
        with self.assertRaises(ValueError):
            stats(self.y[:8640], self.y[:8640], 96000)

    def test_ranges(self):
        p = self.wav("ref", self.y)
        a = self.y * 0.5
        a[self.r : 2 * self.r] = 0
        q = self.wav("candidate", a)
        result = compare(p, [q], 0, None, 1, self.root / "m", [(0, 1), (2, 3)])[
            "candidate"
        ]
        self.assertAlmostEqual(result["samples"]["best_gain"], 2)
        self.assertLess(result["tonal"]["mae_db"], 1e-6)
        with self.assertRaises(ValueError):
            compare(p, [q], 0, None, 1, self.root / "m", [(0, 2), (1, 3)])

    def test_swap(self):
        a = self.y.copy()
        a[:, 1] *= 0.25
        b = a[:, ::-1]
        m = metrics([stats(a, b, self.r)])
        self.assertLess(m["envelope"]["raw_error_power"], 1e-10)
        self.assertGreater(m["channel_envelope"]["raw_error_power"], 0.1)
        p = self.wav("ref", a)
        q = self.wav("dry", b)
        self.assertAlmostEqual(
            swaps(p, q, [], 1)["tests"][str(q)]["keep_minus_swap_relative"], 4
        )
        x = self.y * 0.15
        s = self.wav("stem", b)
        other = self.wav("other", x)
        p = self.wav("sum", a + x)
        q = self.wav("mix", b + x)
        z = swaps(p, q, [s, other], 1)
        self.assertGreater(z["tests"][str(s)]["keep_minus_swap_relative"], 0)
        self.assertLess(z["tests"][str(other)]["keep_minus_swap_relative"], 0)

    def test_treble(self):
        a = self.y
        f = np.fft.rfftfreq(len(a), 1 / self.r)
        b = np.fft.irfft(np.fft.rfft(a, axis=0) * (f <= 8000)[:, None], axis=0)
        bands = tonal([(len(a), bandpower(a, self.r), bandpower(b, self.r))])["bands"]
        self.assertLess(max(v["shape_db"] for v in bands if v["hz"] > 10000), -20)

    def test_meter(self):
        t = np.arange(len(self.y)) / self.r
        z = np.repeat((0.5 * np.sin(2 * np.pi * 1000 * t))[:, None], 2, axis=1)
        m = meter(self.wav("mono", z), 1)
        self.assertIsNone(m["side_mid_db"])
        self.assertAlmostEqual(m["crest_db"], 3.01, places=2)
        if "true_peak_dbtp" in m:
            self.assertAlmostEqual(m["true_peak_dbtp"], -6.0, delta=0.2)
            self.assertIsNotNone(m["integrated_lufs"])


if __name__ == "__main__":
    unittest.main()
