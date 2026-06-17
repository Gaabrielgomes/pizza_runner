import heapq
from typing import List, Tuple, Optional


def astar(
    grid: List[List[int]],
    start: Tuple[int, int],
    goal: Tuple[int, int],
    walkable: int = 0,
) -> Optional[List[Tuple[int, int]]]:
    
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    size = rows * cols

    if start == goal:
        return [start]

    sr, sc = start
    gr, gc = goal
    start_idx = sr * cols + sc
    goal_idx  = gr * cols + gc

    INF = float("inf")

    g_score:   List[float] = [INF] * size
    came_from: List[int]   = [-1]  * size
    g_score[start_idx] = 0.0

    h0 = abs(sr - gr) + abs(sc - gc)
    heap = [(float(h0), 0.0, start_idx)]

    flat_grid = [cell for row in grid for cell in row]

    while heap:
        f_cur, g_cur, cur = heapq.heappop(heap)

        if cur == goal_idx:
            return _reconstruct(came_from, goal_idx, cols)

        if g_cur > g_score[cur]:
            continue

        r, c = divmod(cur, cols)

        # Expand 4 neighbours
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            nb = nr * cols + nc
            if flat_grid[nb] != walkable:
                continue

            ng = g_cur + 1.0
            if ng < g_score[nb]:
                g_score[nb]   = ng
                came_from[nb] = cur
                f = ng + abs(nr - gr) + abs(nc - gc)
                heapq.heappush(heap, (f, ng, nb))

    return None


def _reconstruct(
    came_from: List[int],
    goal_idx: int,
    cols: int,
) -> List[Tuple[int, int]]:
    path = []
    cur  = goal_idx
    while cur != -1:
        path.append(divmod(cur, cols))
        cur = came_from[cur]
    path.reverse()
    return path
