import math
from typing import List, Tuple

TSP_EXACT_LIMIT = 15  # switch to heuristic above this threshold


def solve_tsp(points: List[Tuple[float, float]]) -> List[int]:
    n = len(points)
    if n <= 1:
        return [0, 0]
    if n == 2:
        return [0, 1, 0]

    dist = _build_dist_matrix(points)

    if n <= TSP_EXACT_LIMIT:
        tour = _held_karp(dist, n)
    else:
        tour = _nearest_neighbour(dist, n)
        tour = _two_opt(tour, dist)

    return tour


def tour_total_distance(
    tour: List[int], points: List[Tuple[float, float]]
) -> float:
    total = 0.0
    for i in range(len(tour) - 1):
        a, b = points[tour[i]], points[tour[i + 1]]
        total += math.hypot(b[0] - a[0], b[1] - a[1])
    return total


def _build_dist_matrix(
    points: List[Tuple[float, float]],
) -> List[List[float]]:
    n = len(points)
    dist = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                dx = points[i][0] - points[j][0]
                dy = points[i][1] - points[j][1]
                dist[i][j] = math.hypot(dx, dy)
    return dist


def _held_karp(dist: List[List[float]], n: int) -> List[int]:
    INF = float("inf")
    full_mask = (1 << n) - 1

    dp = [[INF] * n for _ in range(1 << n)]
    parent = [[-1] * n for _ in range(1 << n)]

    dp[1][0] = 0.0

    for mask in range(1 << n):
        for u in range(n):
            if dp[mask][u] == INF:
                continue
            if not (mask >> u & 1):
                continue
            for v in range(n):
                if mask >> v & 1:
                    continue
                new_mask = mask | (1 << v)
                new_cost = dp[mask][u] + dist[u][v]
                if new_cost < dp[new_mask][v]:
                    dp[new_mask][v] = new_cost
                    parent[new_mask][v] = u

    best_cost = INF
    last = -1
    for u in range(1, n):
        cost = dp[full_mask][u] + dist[u][0]
        if cost < best_cost:
            best_cost = cost
            last = u

    tour = []
    mask = full_mask
    cur = last
    while cur != -1:
        tour.append(cur)
        prev = parent[mask][cur]
        mask ^= (1 << cur)
        cur = prev
    tour.reverse()
    tour.append(0)
    return tour


def _nearest_neighbour(dist: List[List[float]], n: int) -> List[int]:
    visited = [False] * n
    tour = [0]
    visited[0] = True

    for _ in range(n - 1):
        last = tour[-1]
        nearest = -1
        best_d = float("inf")
        for j in range(n):
            if not visited[j] and dist[last][j] < best_d:
                best_d = dist[last][j]
                nearest = j
        tour.append(nearest)
        visited[nearest] = True

    tour.append(0)
    return tour


def _two_opt(tour: List[int], dist: List[List[float]]) -> List[int]:
    improved = True
    best = tour[:]
    n = len(best)

    while improved:
        improved = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b = best[i - 1], best[i]
                c, d = best[j], best[j + 1]
                delta = (dist[a][c] + dist[b][d]) - (dist[a][b] + dist[c][d])
                if delta < -1e-10:
                    best[i : j + 1] = best[i : j + 1][::-1]
                    improved = True

    return best
