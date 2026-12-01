import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import simulate_score
from build_cost_submissions import containment, read_units, validate


def inventory(materials, surfaces=None, historical=()):
    pipes = pd.DataFrame({
        "Pipe ID": list(range(len(materials))),
        "Material": materials,
        "mat": materials,
        "Surface": surfaces or ["grassland"] * len(materials),
        "leak_date": [
            pd.Timestamp("2026-12-31") if i in historical else pd.NaT
            for i in range(len(materials))
        ],
    })
    return pipes, pipes.loc[pipes.leak_date.notna(), ["Pipe ID"]]


def validate_fixture(units, pipes, history, starts, ends, lengths):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "circles.csv"
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            for center, radius in units:
                writer.writerow([f"({center[0]}, {center[1]})", radius])
        return validate(
            path, pipes, history, starts, ends, (starts + ends) / 2,
            lengths, pipes.Material.eq("cast iron").to_numpy(),
        )


def simulate_fixture(inside, radii, pipes, lengths, events=()):
    hazards = np.zeros((len(pipes), len(simulate_score.YEARS)))
    for pipe, year in events:
        hazards[pipe, year - 2027] = 1
    return simulate_score.simulate(
        [np.array(ids) for ids in inside], np.array(radii), pipes, lengths,
        hazards, [np.array([41.0])] * len(pipes), sims=1, seed=0,
    ).iloc[0]


class ConstructionAccounting(unittest.TestCase):
    def test_validator_half_cent_and_adjacent_charges(self):
        pipes, history = inventory(["cast iron"])
        point = np.zeros((1, 2))
        for area_term, expected in [(0.124999, 100.12), (0.125, 100.13), (0.125001, 100.13)]:
            with self.subTest(area_term=area_term):
                radius = math.sqrt((area_term / 3) ** (1 / 0.85) / math.pi)
                report = validate_fixture([((0, 0), radius)], pipes, history, point, point, np.zeros(1))
                self.assertEqual(report["construction_cost"], expected)

    def test_simulator_half_cent_agrees_with_validator(self):
        pipes, _ = inventory(["cast iron"])
        radius = math.sqrt((0.125 / 3) ** (1 / 0.85) / math.pi)
        result = simulate_fixture([[0]], [radius], pipes, np.zeros(1))
        self.assertEqual(result.construction, 100.13)

    def test_validator_accepts_exact_cent_balance(self):
        # Supply synthetic billing lengths independently of containment points
        # to isolate exact budget arithmetic from geometric area.
        pipes, history = inventory(["cast iron", "cast iron"])
        points = np.array([[0., 0.], [1., 0.]])
        lengths = (np.array([9_999_899.99, 100.01]) - 100) / 200
        report = validate_fixture([(point, 0) for point in points], pipes, history, points, points, lengths)
        self.assertEqual(report["completion_year"], 2027)
        self.assertEqual(report["annual_execution"][0]["budget_balance"], 0)

    def test_simulator_accepts_exact_cent_balance(self):
        pipes, _ = inventory(["cast iron", "cast iron"])
        lengths = (np.array([9_999_899.99, 100.01]) - 100) / 200
        result = simulate_fixture([[0], [1]], [0, 0], pipes, lengths)
        self.assertEqual(result.finish, 2027)
        self.assertEqual(result.construction, 10_000_000.)

    def test_carryover_and_blocked_head(self):
        pipes, history = inventory(["cast iron"] * 3)
        points = np.array([[0., 0.], [1., 0.], [2., 0.]])
        lengths = (np.array([6_000_000., 4_000_000.01, 100.]) - 100) / 200
        report = validate_fixture([(point, 0) for point in points], pipes, history, points, points, lengths)
        first, second = report["annual_execution"]
        self.assertEqual((first["year"], first["executed_units"], first["budget_balance"]), (2027, 1, 4_000_000))
        self.assertEqual((second["year"], second["executed_units"], second["budget_balance"]), (2028, 2, 9_999_899.99))
        result = simulate_fixture([[0], [1], [2]], [0, 0, 0], pipes, lengths)
        self.assertEqual(result.finish, 2028)
        self.assertAlmostEqual(result.construction, 10_000_100.01, places=2)

    def test_closed_endpoint_boundary_after_csv_roundtrip(self):
        starts = np.zeros((3, 2))
        ends = np.array([
            [np.nextafter(1., 0.), 0.], [1., 0.], [np.nextafter(1., 2.), 0.],
        ])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "circles.csv"
            path.write_text('"(0, 0)",1.000000000\n', encoding="utf-8")
            units = read_units(path)
        self.assertEqual(units[0][1], 1.)
        found = containment(units, cKDTree((starts + ends) / 2), starts, ends)
        simulated = simulate_score.containment(
            np.array([[0., 0.]]), np.array([1.]), starts, ends,
            np.linalg.norm(ends - starts, axis=1),
        )
        self.assertEqual(set(found[0]), {0, 1})
        self.assertEqual(set(simulated[0]), {0, 1})

    def test_historical_repair_surface_and_overlap(self):
        pipes, history = inventory(
            ["cast iron", "polyurethane", "cast iron"],
            ["road", "structure", "grassland"], historical=(0,),
        )
        starts = np.array([[-1., 0.]] * 3)
        ends = -starts
        lengths = np.linalg.norm(ends - starts, axis=1)
        units = [((0, 0), 2), ((0, 0), 2)]
        expected = round(100 + 70 * (4 * math.pi) ** 0.85 + 400, 2)
        report = validate_fixture(units, pipes, history, starts, ends, lengths)
        result = simulate_fixture([[0, 1, 2]] * 2, [2, 2], pipes, lengths)
        self.assertEqual(report["construction_cost"], expected)
        self.assertEqual(report["skipped_units"], 1)
        self.assertEqual(result.construction, expected)

    def test_annual_leaks_before_same_year_and_after_work(self):
        pipes, _ = inventory(["cast iron"] * 4)
        lengths = np.array([49_999.5, 1., 1., 1.])
        # The first circle consumes all of 2027's budget. Pipe 1 leaks in
        # 2027 and avoids a 2028 replacement charge. Pipe 2 is protected
        # in 2028 at lag zero. Uncovered pipe 3 leaks after work completes.
        result = simulate_fixture(
            [[0], [1], [2]], [0, 0, 0], pipes, lengths,
            events=[(1, 2027), (2, 2028), (3, 2029)],
        )
        self.assertEqual(result.finish, 2028)
        self.assertEqual(result.construction, 10_000_300.)
        self.assertEqual(result.leaks, 2)
        self.assertEqual(result.repair, 82.)
