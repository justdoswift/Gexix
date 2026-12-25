#!/usr/bin/env python3
"""Draws the Gexix app icon mark: a slanted crimson blood drop cradled between
two opposing diagonal corner brackets (the split-pane terminal corners).

Geometry follows the Kinetic Cut system: a 10 degree forward italic slant is
baked into centerline coordinates around cy=128, every structural limb is a
closed 17 u ribbon with true circular terminals, and every stencil gap is wide.
Outputs the transparent 256x256 foreground in both polarities:
  assets/icon/crimson-drop.svg          dark ink #121216 (for light bases)
  assets/icon/crimson-drop-reverse.svg  light ink #F6F6F3 (for dark/crimson bases)
"""
from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "icon"

SLANT = math.radians(10.0)
HALF = 8.5  # 17 u ribbon -> 8.5 u half width
CORNER_FILLET = 22.0  # outer corner radius of a bracket
STEPS = 10


def slant(px: float, py: float) -> tuple[float, float]:
    """Forward italic shear around cy=128, baked into coordinates."""
    return px - (py - 128.0) * math.tan(SLANT), py


def unit(dx: float, dy: float) -> tuple[float, float]:
    length = math.hypot(dx, dy)
    return dx / length, dy / length


def fillet_polyline(points: list[tuple[float, float]], radius: float) -> list[tuple[float, float]]:
    """Rounds every interior corner of an open polyline with a tangent arc."""
    out: list[tuple[float, float]] = [points[0]]
    for i in range(1, len(points) - 1):
        ax, ay = points[i - 1]
        px, py = points[i]
        bx, by = points[i + 1]
        ux, uy = unit(ax - px, ay - py)
        vx, vy = unit(bx - px, by - py)
        cos_theta = max(-1.0, min(1.0, ux * vx + uy * vy))
        theta = math.acos(cos_theta)
        if theta > math.pi - 1e-6:
            out.append((px, py))
            continue
        t_len = radius / math.tan(theta / 2.0)
        t1 = (px + ux * t_len, py + uy * t_len)
        t2 = (px + vx * t_len, py + vy * t_len)
        bx_dir = unit(ux + vx, uy + vy)
        c_dist = radius / math.sin(theta / 2.0)
        cx, cy = px + bx_dir[0] * c_dist, py + bx_dir[1] * c_dist
        a0 = math.atan2(t1[1] - cy, t1[0] - cx)
        a1 = math.atan2(t2[1] - cy, t2[0] - cx)
        delta = a1 - a0
        while delta > math.pi:
            delta -= 2 * math.pi
        while delta < -math.pi:
            delta += 2 * math.pi
        for k in range(STEPS + 1):
            a = a0 + delta * k / STEPS
            out.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    out.append(points[-1])
    return out


def ribbon_outline(pts: list[tuple[float, float]], half: float) -> list[tuple[float, float]]:
    """Expands an already-slanted centerline perpendicularly by +-half with
    circular joins and round caps, returning one closed polygon."""
    n = len(pts)
    normals: list[tuple[float, float]] = []
    for i in range(n - 1):
        dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        ux, uy = unit(dx, dy)
        normals.append((-uy, ux))
    left: list[tuple[float, float]] = []
    right: list[tuple[float, float]] = []
    for i in range(n):
        if i == 0:
            nx, ny = normals[0]
            scale = 1.0
        elif i == n - 1:
            nx, ny = normals[-1]
            scale = 1.0
        else:
            ax, ay = normals[i - 1]
            bx, by = normals[i]
            nx, ny = unit(ax + bx, ay + by)
            scale = 1.0 / max(0.2, nx * ax + ny * ay)
        left.append((pts[i][0] + nx * half * scale, pts[i][1] + ny * half * scale))
        right.append((pts[i][0] - nx * half * scale, pts[i][1] - ny * half * scale))

    def cap(center: tuple[float, float], start: tuple[float, float], sweep: float, steps: int = 14) -> list[tuple[float, float]]:
        a0 = math.atan2(start[1] - center[1], start[0] - center[0])
        return [(center[0] + half * math.cos(a0 + sweep * k / steps), center[1] + half * math.sin(a0 + sweep * k / steps)) for k in range(1, steps)]

    end_dir = unit(pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
    travel = math.atan2(end_dir[1], end_dir[0])
    a_left = math.atan2(left[-1][1] - pts[-1][1], left[-1][0] - pts[-1][0])
    # Sweep the end cap through the direction of travel (decreasing angle).
    sweep_end = -math.pi
    end_cap = cap(pts[-1], left[-1], sweep_end)
    # Start cap bulges backward (against the travel direction).
    start_cap = cap(pts[0], right[0], -math.pi)
    _ = travel
    return left + end_cap + list(reversed(right)) + start_cap


def fmt(points: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in points) + " Z"


def bracket(corner: tuple[float, float], horiz_end: tuple[float, float], vert_end: tuple[float, float]) -> list[tuple[float, float]]:
    """One L-shaped bracket: horizontal arm end -> corner -> vertical arm end."""
    # Round the one corner with an arc of the centerline radius, then slant the
    # sampled centerline before expanding it into the ribbon.
    r = CORNER_FILLET - HALF
    rounded = fillet_polyline([horiz_end, corner, vert_end], r)
    slanted = [slant(x, y) for x, y in rounded]
    return ribbon_outline(slanted, HALF)


def drop(apex: tuple[float, float], center: tuple[float, float], radius: float) -> list[tuple[float, float]]:
    """A solid blood drop: pointed apex, circular belly, tangent sides."""
    ax, ay = apex
    cx, cy = center
    d = math.hypot(cx - ax, cy - ay)
    alpha = math.acos(radius / d)  # angle between C->A and the tangent radius
    # C->A points straight up (-90 degrees) when the apex is above the belly.
    base = math.atan2(ay - cy, ax - cx)
    # Tangent points on the belly: one on the right side, one on the left.
    a_left_side = base - alpha
    a_right_side = base + alpha
    # Walk from the right-side tangent the long way round through the bottom
    # to the left-side tangent, then close back up to the apex.
    sweep = (a_left_side - a_right_side) % (2 * math.pi)
    pts: list[tuple[float, float]] = [apex]
    steps = 72
    for k in range(steps + 1):
        a = a_right_side + sweep * k / steps
        pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    return [slant(x, y) for x, y in pts]


# --- composition -----------------------------------------------------------
# Optical core (unsheared): the drop spans y 72..184, centred near x=128.
DROP_APEX = (128.0, 70.0)
DROP_CENTER = (128.0, 142.0)
DROP_RADIUS = 40.0

# Opposing diagonal corner brackets. The top-left bracket sits above-left of
# the drop; the bottom-right one below-right, mirroring it through the centre.
TL_CORNER = (64.0, 56.0)
TL_H_END = (99.0, 56.0)
TL_V_END = (64.0, 114.0)

BR_CORNER = (200.0, 200.0)
BR_H_END = (168.0, 200.0)
BR_V_END = (200.0, 132.0)


def build_mark(ink: str) -> str:
    tl = bracket(TL_CORNER, TL_H_END, TL_V_END)
    br = bracket(BR_CORNER, BR_H_END, BR_V_END)
    dr = drop(DROP_APEX, DROP_CENTER, DROP_RADIUS)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">\n'
        '  <title>Gexix Crimson Drop</title>\n'
        f'  <path id="bracket-top-left" d="{fmt(tl)}" fill="{ink}" fill-rule="evenodd"/>\n'
        f'  <path id="bracket-bottom-right" d="{fmt(br)}" fill="{ink}" fill-rule="evenodd"/>\n'
        f'  <path id="crimson-drop" d="{fmt(dr)}" fill="{ink}" fill-rule="evenodd"/>\n'
        '</svg>\n'
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "crimson-drop.svg").write_text(build_mark("#121216"), encoding="utf-8")
    (OUT / "crimson-drop-reverse.svg").write_text(build_mark("#F6F6F3"), encoding="utf-8")
    print("wrote", OUT / "crimson-drop.svg", "and reverse")


if __name__ == "__main__":
    main()
