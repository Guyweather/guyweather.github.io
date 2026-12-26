import unittest
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from hashlib import sha256
from phase1_inference import Shadow, receipt
from forecast_features import UNITS, VARIABLES, vector


class InferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        origin = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.now = origin + timedelta(hours=23, minutes=30)
        self.rows = [
            dict(
                location="Lethem",
                issued=origin,
                available=origin + timedelta(minutes=30),
                valid=origin + timedelta(hours=i),
                previous_day=1,
                source="gfs_seamless",
                units=UNITS,
                raw=dict(zip(VARIABLES, [25 + i / 10, 1, 80, 11])),
            )
            for i in range(1, 25)
        ]
        self.receipts = set(map(receipt, self.rows))

    def run_model(self, family, variable=VARIABLES[0], rows=None, digest=None):
        if digest is None:
            suffix = "pt" if family == "lstm" else "joblib"
            digest = sha256(
                (self.root / f"{variable}_{family}.{suffix}").read_bytes()
            ).hexdigest()
        runner = Shadow(
            self.root, {("Lethem", variable, 1): (family, digest)}, self.receipts
        )
        out = runner.predict(self.rows if rows is None else rows, self.now, variable)
        self.assertFalse(out["publication_allowed"])
        return out

    def test_phase1_exclusions_precede_model_loading(self):
        from unittest.mock import patch
        from ai_promotion import LOCATIONS

        for site in sorted(LOCATIONS | {"Georgetown"}):
            for lead in range(1, 11):
                row = dict(
                    self.rows[-1],
                    location=site,
                    previous_day=lead,
                    valid=self.rows[0]["issued"] + timedelta(days=lead),
                )
                pins = {(site, v, lead): ("ridge", "mock pin") for v in VARIABLES}
                with patch(
                    "phase1_inference._load", return_value=lambda x: 12.0
                ) as loader:
                    result = Shadow(self.root, pins, {receipt(row)}).forecast(
                        [row], self.now
                    )
                count = 0
                for v, out in result.items():
                    excluded = (
                        v == "precipitation"
                        or site == "Georgetown"
                        or lead > 7
                        or (
                            site == "Karasabai"
                            and lead in (5, 6)
                            and v == "wind_speed_10m"
                        )
                    )
                    self.assertEqual(out["raw"], row["raw"][v])
                    self.assertFalse(out["publication_allowed"])
                    self.assertEqual(out["candidate"], None if excluded else 12.0)
                    count += int(not excluded)
                self.assertEqual(loader.call_count, count)

    def test_safe_fallback(self):
        for rows in [
            self.rows[:-1],
            [],
            self.rows[1:],
            self.rows[:3] + self.rows[2:-1] + self.rows[-1:],
            self.rows[:-1] + [dict(self.rows[-1], available=self.now)],
            [dict(self.rows[-1], location="Annai")],
        ]:
            self.assertIsNone(
                self.run_model("lstm", rows=rows, digest="bad")["candidate"]
            )
        self.assertEqual(self.run_model("ridge", digest="bad")["raw"], 27.4)
        self.assertIsNone(
            self.run_model("ridge", rows=[dict(self.rows[-1], units={})], digest="bad")[
                "raw"
            ]
        )

    def test_late_raw_and_unverified_history(self):
        late = dict(self.rows[-1], available=self.now + timedelta(minutes=1))
        self.assertIsNone(self.run_model("ridge", rows=[late], digest="bad")["raw"])
        self.receipts.clear()
        out = self.run_model("ridge", digest="bad")
        self.assertEqual(out["raw"], 27.4)
        self.assertEqual(out["reason"], "unverified or incomplete forecast history")
        self.assertIsNone(out["candidate"])

    def test_tabular(self):
        import numpy as np, joblib
        from sklearn.linear_model import Ridge
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.neural_network import MLPRegressor
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        from lightgbm import LGBMRegressor
        from xgboost import XGBRegressor

        x = np.asarray([vector(r, r["available"]) for r in self.rows])
        y = x[:, 0] + 0.5
        models = dict(
            ridge=Ridge(),
            random_forest=RandomForestRegressor(n_estimators=3, random_state=1),
            xgboost=XGBRegressor(n_estimators=3, n_jobs=1),
            lightgbm=LGBMRegressor(
                n_estimators=3, min_child_samples=2, verbosity=-1, n_jobs=1
            ),
            mlp=make_pipeline(
                StandardScaler(),
                MLPRegressor(hidden_layer_sizes=(4,), solver="lbfgs", random_state=1),
            ),
        )
        for family, model in models.items():
            with self.subTest(family=family):
                model.fit(x, y)
                joblib.dump(model, self.root / f"temperature_2m_{family}.joblib")
                out = self.run_model(family)
                self.assertIsNotNone(out["candidate"], out)
                self.assertAlmostEqual(
                    out["candidate"], float(model.predict(x[-1:])[0]), places=5
                )
                self.assertEqual(out["raw"], 27.4)
                self.assertIsNone(self.run_model(family, digest="bad")["candidate"])
        for variable, target, expected in zip(
            VARIABLES[1:], [-1, 120, -5], [0, 100, 0]
        ):
            joblib.dump(
                Ridge().fit(x, np.full(24, target)),
                self.root / f"{variable}_ridge.joblib",
            )
            self.assertEqual(self.run_model("ridge", variable)["candidate"], expected)

    def test_lstm(self):
        import numpy as np, torch
        from run_lstm_export import LSTM

        torch.manual_seed(42)
        model = LSTM(11).eval()
        ck = dict(
            state=model.state_dict(),
            mean=np.ones(11),
            scale=np.full(11, 2.0),
            ym=25.0,
            ys=3.0,
            sequence_length=24,
        )
        path = self.root / "temperature_2m_lstm.pt"
        torch.save(ck, path)
        x = torch.tensor(
            [vector(r, r["available"]) for r in self.rows], dtype=torch.float32
        )
        with torch.no_grad():
            expected = (model(((x - 1) / 2).unsqueeze(0)) * 3 + 25).item()
        out = self.run_model("lstm")
        self.assertIsNotNone(out["candidate"], out)
        self.assertAlmostEqual(out["candidate"], expected, places=5)
        for rows in [self.rows[1:], self.rows[:5] + [self.rows[4]] + self.rows[6:]]:
            self.assertIsNone(self.run_model("lstm", rows=rows)["candidate"])
        ck["scale"][0] = 0
        torch.save(ck, path)
        self.assertIsNone(self.run_model("lstm")["candidate"])
