import math
import random
import unittest

import numpy as np

from diagonal import smooth_route, waypoints_to_turn_commands
from occupancy import build_occupancy_matrix, cell_to_world
from planner import plan_route

AXIS_TO_CMD = {(1, 0): "forward", (-1, 0): "back", (0, -1): "left", (0, 1): "right"}
CELL = 50


def fly(cmds, start_xy):
    """Replay cw/ccw/forward commands and return the world (x, y) points the drone passes through."""
    fwd = np.array(next(k for k, v in AXIS_TO_CMD.items() if v == "forward"), float)
    right = np.array(next(k for k, v in AXIS_TO_CMD.items() if v == "right"), float)
    pos, heading, pts = np.array(start_xy, float), 0.0, [tuple(start_xy)]
    for cmd in cmds:
        name, val = cmd.split()
        val = int(val)
        if name == "cw":
            heading += val
        elif name == "ccw":
            heading -= val
        else:
            h = math.radians(heading)
            pos = pos + val * (math.cos(h) * fwd + math.sin(h) * right)
            pts.append(tuple(pos))
    return pts


def min_clearance_cm(pts, grid, x_min, y_min):
    """Smallest distance (cm) from the flown polyline to any obstacle cell square, by dense sampling."""
    obs = np.array([cell_to_world(tuple(c), x_min, y_min, CELL) for c in np.argwhere(np.asarray(grid) == 1)], float)
    if len(obs) == 0:
        return math.inf
    best = math.inf
    for a, b in zip(pts, pts[1:]):
        n = max(2, int(math.dist(a, b)))  # ~1 sample per cm
        s = np.linspace(a, b, n)
        d = np.abs(s[:, None, :] - obs[None, :, :]) - CELL / 2  # distance outside each square, per axis
        best = min(best, np.hypot(*np.clip(d, 0, None).transpose(2, 0, 1)).min())
    return best


class DiagonalSafetyTest(unittest.TestCase):
    def check(self, grid, start, end, clearance_cm, x_min=0, y_min=0):
        route = plan_route(grid, start, end)
        self.assertIsNotNone(route)
        wps = smooth_route(grid, route, clearance_cm / CELL)
        cmds = waypoints_to_turn_commands(wps, x_min, y_min, CELL, AXIS_TO_CMD)
        start_xy = cell_to_world(start, x_min, y_min, CELL)
        pts = fly(cmds, start_xy)
        end_xy = cell_to_world(end, x_min, y_min, CELL)
        self.assertLess(math.dist(pts[-1], end_xy), 5, f"lands {pts[-1]} not {end_xy}; {cmds}")
        gap = min_clearance_cm(pts, grid, x_min, y_min)
        self.assertGreaterEqual(gap, clearance_cm - 2, f"passes {gap:.1f} cm from an obstacle; {cmds}")

    def test_example_input(self):
        grid, s, e = build_occupancy_matrix(-200, 900, -200, 400, (200, -100), (500, 0),
                                            [(350, y) for y in range(-100, 101, 10)], CELL)
        for c in (0, 20):
            self.check(grid, s, e, c, -200, -200)

    def test_no_squeeze_between_touching_corners(self):
        g = np.zeros((5, 5), np.uint8)
        for i in range(5):
            if i != 2:
                g[i, 4 - i] = 1  # anti-diagonal wall with corner-touching cells
        g[2, 2] = 1
        if plan_route(g, (0, 0), (4, 4)):
            self.check(g, (0, 0), (4, 4), 0)

    def test_one_cell_gap_in_wall(self):
        g = np.zeros((9, 15), np.uint8)
        g[:, 7] = 1
        g[6, 7] = 0
        self.check(g, (0, 0), (8, 14), 0)
        self.check(g, (0, 0), (8, 14), 20)

    def test_long_shallow_line_grazing_corners(self):
        g = np.zeros((6, 40), np.uint8)
        g[0, 10:30] = 1
        g[3:, 20] = 1
        self.check(g, (1, 0), (5, 39), 0)
        self.check(g, (1, 0), (5, 39), 20)

    def test_serpentine_many_legs(self):
        g = np.zeros((23, 21), np.uint8)
        for r in range(2, 20, 4):
            g[r, :19] = 1
            g[r + 2, 2:] = 1
        self.check(g, (0, 0), (22, 20), 20)

    def test_clearance_larger_than_half_cell(self):
        g = np.zeros((5, 10), np.uint8)
        g[0, 3:7] = 1
        with self.assertRaises(ValueError):
            self.check(g, (1, 0), (1, 9), 30)

    def test_random_grids(self):
        rng = random.Random(0)
        for _ in range(300):
            rows, cols = rng.randint(3, 20), rng.randint(3, 20)
            g = (np.random.default_rng(rng.randint(0, 10**9)).random((rows, cols)) < rng.uniform(0.1, 0.35)).astype(np.uint8)
            s, e = (rng.randrange(rows), rng.randrange(cols)), (rng.randrange(rows), rng.randrange(cols))
            g[s] = g[e] = 0
            if s == e or plan_route(g, s, e) is None:
                continue
            with self.subTest(grid=g.tolist(), start=s, end=e):
                self.check(g, s, e, 20)


if __name__ == "__main__":
    unittest.main()