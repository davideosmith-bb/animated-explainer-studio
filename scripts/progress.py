"""Sample an open polyline at a fraction of its total length."""
from math import dist, isfinite

def point_at(points, fraction):
    points = [(float(x), float(y)) for x, y in points]
    if not points or not isfinite(fraction) or not all(isfinite(c) for p in points for c in p):
        raise ValueError("Provide finite coordinates and progress")
    lengths = [dist(a, b) for a, b in zip(points, points[1:])]
    remaining = sum(lengths) * max(0, min(1, fraction))
    for a, b, length in zip(points, points[1:], lengths):
        if length and remaining <= length:
            return tuple(x + (y-x)*remaining/length for x, y in zip(a, b))
        remaining -= length
    return points[-1]
