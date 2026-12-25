"""Level analysis on a grid (rows of strings or lists; '#' or 1 = wall). Use on a top-down
rasterization of a blockout to check sightlines, timings, chokepoints and spawns before art.
Cells are (x, y); distances in cells unless a cell size is given."""
import math
from collections import deque

def solid(grid, x, y): return not (0 <= y < len(grid) and 0 <= x < len(grid[0])) or grid[y][x] in ('#', 1)
def floor_cells(grid): return [(x, y) for y in range(len(grid)) for x in range(len(grid[0])) if not solid(grid, x, y)]

def line_of_sight(grid, a, b):
    """True if the straight line between two cell centres crosses no wall."""
    (x0, y0), (x1, y1) = a, b; n = int(max(abs(x1 - x0), abs(y1 - y0)) * 4) + 1
    return not any(solid(grid, math.floor(x0 + .5 + (x1 - x0) * i / n), math.floor(y0 + .5 + (y1 - y0) * i / n)) for i in range(n + 1))
def visible_from(grid, origin, max_range=math.inf):
    return [c for c in floor_cells(grid) if math.dist(c, origin) <= max_range and line_of_sight(grid, origin, c)]
def exposure_map(grid, max_range=math.inf):
    """{cell: fraction of the floor that can see it}. High = dangerous open ground, low = safe."""
    cells = floor_cells(grid); n = max(len(cells) - 1, 1)
    return {c: (len(visible_from(grid, c, max_range)) - 1) / n for c in cells}
def longest_sightline(grid):
    """(length, a, b): compare with weapon ranges; very long lines favour snipers."""
    best = (0.0, None, None); cells = floor_cells(grid)
    for i, a in enumerate(cells):
        for b in cells[i + 1:]:
            d = math.dist(a, b)
            if d > best[0] and line_of_sight(grid, a, b): best = (d, a, b)
    return best

def distance_field(grid, sources, diagonal=True):
    """Walking distance from the nearest source to every reachable cell (Dijkstra, diagonals cost 1.414)."""
    import heapq
    dist = {s: 0.0 for s in sources}; heap = [(0.0, s) for s in sources]; heapq.heapify(heap)
    steps = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0)]
    if diagonal: steps += [(1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))]
    while heap:
        d, (x, y) = heapq.heappop(heap)
        if d > dist[(x, y)]: continue
        for dx, dy, cost in steps:
            nx, ny = x + dx, y + dy
            if solid(grid, nx, ny) or (dx and dy and (solid(grid, x + dx, y) or solid(grid, x, y + dy))): continue   # no corner cutting
            if d + cost < dist.get((nx, ny), math.inf): dist[(nx, ny)] = d + cost; heapq.heappush(heap, (d + cost, (nx, ny)))
    return dist
def shortest_path(grid, a, b):
    field = distance_field(grid, [b])
    if a not in field: return None
    path, cur = [a], a
    while cur != b:
        x, y = cur
        cur = min(((nx, ny) for nx in (x - 1, x, x + 1) for ny in (y - 1, y, y + 1) if (nx, ny) in field and (nx, ny) != (x, y)
                   and not (nx != x and ny != y and (solid(grid, nx, y) or solid(grid, x, ny)))),
                  key=lambda c: field[c] + math.dist(c, (x, y)))
        path.append(cur)
    return path
def travel_time(grid, a, b, cell_size=1.0, speed=5.0):
    d = distance_field(grid, [a]).get(b); return None if d is None else d * cell_size / speed
def time_to_contact(grid, spawn_a, spawn_b, cell_size=1.0, speed=5.0):
    """Seconds until two teams running at each other meet: half the route. Shooters often aim for 8-15 s."""
    t = travel_time(grid, spawn_a, spawn_b, cell_size, speed); return None if t is None else t / 2
def objective_balance(grid, spawns_a, spawns_b, objective, cell_size=1.0, speed=5.0):
    """(seconds for A, seconds for B, difference). A difference above about one second favours a side."""
    fa, fb = distance_field(grid, spawns_a), distance_field(grid, spawns_b)
    ta, tb = fa[objective] * cell_size / speed, fb[objective] * cell_size / speed
    return ta, tb, abs(ta - tb)

def clearance_map(grid):
    """{cell: distance in cells to the nearest wall (Chebyshev)}. 1 = touching a wall."""
    walls = [(x, y) for y in range(-1, len(grid) + 1) for x in range(-1, len(grid[0]) + 1) if solid(grid, x, y)]
    dist = {w: 0 for w in walls}; queue = deque(walls)
    while queue:
        x, y = queue.popleft()
        for nx in (x - 1, x, x + 1):
            for ny in (y - 1, y, y + 1):
                if (nx, ny) not in dist and not solid(grid, nx, ny): dist[(nx, ny)] = dist[(x, y)] + 1; queue.append((nx, ny))
    return {c: d for c, d in dist.items() if d > 0}
def chokepoints(grid, a, b, max_clearance=1):
    """Cells of the shortest route from a to b that are narrow (corridors, doors): where fights
    and grenades concentrate. Check that every choke has a second route around it."""
    path = shortest_path(grid, a, b); clear = clearance_map(grid)
    return [c for c in (path or []) if clear[c] <= max_clearance]
def alternative_routes(grid, a, b, blocked_cell):
    """Is there still a route when one cell (a choke) is blocked? False means a single point of failure."""
    g = [list(row) for row in grid]; g[blocked_cell[1]][blocked_cell[0]] = '#'
    return b in distance_field(g, [a])
def cover_ratio(grid):
    """Fraction of floor next to a wall or obstacle. Arena combat spaces often sit around 0.3-0.5."""
    cells = floor_cells(grid); clear = clearance_map(grid)
    return sum(1 for c in cells if clear[c] == 1) / max(len(cells), 1)

def pick_spawn(grid, spawns, enemies, min_distance=8.0):
    """Best spawn: not visible to any enemy, at least min_distance (walking) away, then the one
    farthest from the nearest enemy. Falls back to the farthest if none is safe."""
    if not enemies: return spawns[0]
    field = distance_field(grid, enemies)
    def nearest(s): return field.get(s, math.inf)
    safe = [s for s in spawns if nearest(s) >= min_distance and not any(line_of_sight(grid, s, e) for e in enemies)]
    return max(safe or spawns, key=nearest)

class Heatmap:
    """Accumulate positions of deaths, kills or time spent from playtests or bot matches."""
    def __init__(self, cell_size=1.0): self.cell, self.counts = cell_size, {}
    def add(self, x, y, weight=1.0):
        k = (math.floor(x / self.cell), math.floor(y / self.cell)); self.counts[k] = self.counts.get(k, 0.0) + weight
    def hotspots(self, n=5): return sorted(self.counts.items(), key=lambda kv: -kv[1])[:n]
    def normalized(self):
        top = max(self.counts.values(), default=1.0); return {k: v / top for k, v in self.counts.items()}
    def unused(self, grid): return [c for c in floor_cells(grid) if c not in self.counts]      # space nobody visits
