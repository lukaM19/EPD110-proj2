import math
import numpy as np
from occupancy import cell_to_world


def _segment_hits_box(p0, p1, lo, hi):
    """Liang-Barsky: True if segment p0->p1 touches the axis-aligned box [lo, hi]."""
    t0, t1 = 0.0, 1.0
    for i in range(2):
        d = p1[i] - p0[i]
        if d == 0:
            if p0[i] < lo[i] or p0[i] > hi[i]:
                return False
            continue
        a, b = (lo[i] - p0[i]) / d, (hi[i] - p0[i]) / d
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t0 > t1:
            return False
    return True


def _line_clear(obstacles, a, b, clearance_cells):
    """True if the straight line between cell centres a and b stays clear of every obstacle cell
    (each obstacle cell is treated as a square inflated by clearance_cells)."""
    m = 0.5 + clearance_cells
    r_lo, r_hi = min(a[0], b[0]) - m, max(a[0], b[0]) + m
    c_lo, c_hi = min(a[1], b[1]) - m, max(a[1], b[1]) + m
    for r, c in obstacles:
        if r_lo <= r <= r_hi and c_lo <= c <= c_hi:
            if _segment_hits_box(a, b, (r - m, c - m), (r + m, c + m)):
                return False
    return True


def smooth_route(grid, route, clearance_cells=0.0):
    """Shortcut the A* route: from each waypoint, jump to the furthest later route cell
    that can be reached in a straight line without touching an obstacle."""
    obstacles = [tuple(p) for p in np.argwhere(np.asarray(grid) == 1)]
    waypoints = [route[0]]
    i = 0
    while i < len(route) - 1:
        j = len(route) - 1
        while j > i + 1 and not _line_clear(obstacles, route[i], route[j], clearance_cells):
            j -= 1
        waypoints.append(route[j])
        i = j
    return waypoints


def waypoints_to_turn_commands(waypoints, x_min, y_min, cell_cm, axis_to_cmd, face_start_heading=True):
    """Convert waypoints to 'cw/ccw <deg>' + 'forward <cm>' commands. Heading 0 = initial forward, cw positive."""
    fwd = next(k for k, v in axis_to_cmd.items() if v == "forward")
    right = next(k for k, v in axis_to_cmd.items() if v == "right")
    pts = [cell_to_world(c, x_min, y_min, cell_cm) for c in waypoints]
    cmds, heading = [], 0

    def turn_to(bearing):
        nonlocal heading
        turn = round((bearing - heading + 180) % 360 - 180)
        if turn:
            cmds.append(f"cw {turn}" if turn > 0 else f"ccw {-turn}")
            heading += turn

    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        f = dx * fwd[0] + dy * fwd[1]
        r = dx * right[0] + dy * right[1]
        dist = round(math.hypot(f, r))
        if dist < 20:
            raise ValueError(f"'forward {dist}' is below the Tello 20 cm minimum")
        turn_to(math.degrees(math.atan2(r, f)))
        k = math.ceil(dist / 500)               # Tello max is 500 cm per move
        q, rem = divmod(dist, k)
        cmds += [f"forward {q + 1}"] * rem + [f"forward {q}"] * (k - rem)

    if face_start_heading:
        turn_to(0)
    return cmds