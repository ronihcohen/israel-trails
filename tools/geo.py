import math

def hav(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    return 2 * R * math.asin(math.sqrt(math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2))

def project(pts):
    """lat/lon -> local metres (x east, y south) around the track centre."""
    lat0 = sum(p[0] for p in pts) / len(pts); lon0 = sum(p[1] for p in pts) / len(pts)
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110540
    return [((lo - lon0) * kx, (lat0 - la) * ky) for la, lo in pts]

def rdp_mask(xy, eps):
    """Douglas-Peucker; returns a keep-mask."""
    keep = [False] * len(xy); keep[0] = keep[-1] = True
    stack = [(0, len(xy) - 1)]
    while stack:
        i, j = stack.pop()
        (x1, y1), (x2, y2) = xy[i], xy[j]
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy)
        best, idx = -1.0, None
        for k in range(i + 1, j):
            x, y = xy[k]
            # closed span (start == end): fall back to distance from that point
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / L if L > 1e-6 else math.hypot(x - x1, y - y1)
            if d > best: best, idx = d, k
        if idx is not None and best > eps:
            keep[idx] = True; stack += [(i, idx), (idx, j)]
    return keep
