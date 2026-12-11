"""Single-source and all-pairs distances, with exact rational arithmetic."""
from dataclasses import dataclass
from heapq import heappop, heappush
from math import inf

from .model import Algorithm, DiGraph, GraphError, Walk
from .traversal import Traversal


@dataclass
class Distances:
    distance: list
    parent: list
    parent_edge: list

    def path_to(self, v):
        if type(v) is not int or not 0 <= v < len(self.parent):
            raise GraphError("invalid target")
        if self.distance[v] == inf:
            return None
        cost = self.distance[v]
        vertices, edges = [v], []
        while self.parent[v] is not None:
            edges.append(self.parent_edge[v])
            v = self.parent[v]
            vertices.append(v)
        return Walk(vertices[::-1], edges[::-1], cost)


@dataclass
class AllPairs:
    distance: list
    next_vertex: list

    def path(self, u, v):
        n = len(self.distance)
        if any(type(i) is not int or not 0 <= i < n for i in (u, v)):
            raise GraphError("invalid endpoints")
        if self.next_vertex[u][v] is None:
            return []
        route = [u]
        while u != v:
            u = self.next_vertex[u][v]
            route.append(u)
        return route


class ShortestPaths(Algorithm):
    def _start(self, source):
        g = self.g
        g.vertex(source)
        result = Distances([inf] * g.n, [None] * g.n, [None] * g.n)
        result.distance[source] = 0
        return result

    def _relax(self, result, u, v, eid):
        if result.distance[u] == inf:
            return False
        cost = result.distance[u] + self.g.edges[eid].weight
        if cost >= result.distance[v]:
            return False
        result.distance[v] = cost
        result.parent[v] = u
        result.parent_edge[v] = eid
        return True

    def dijkstra(self, source):
        if any(e.weight < 0 for e in self.g.edges):
            raise GraphError("Dijkstra requires nonnegative weights")
        result = self._start(source)
        queue = [(0, source)]
        while queue:
            cost, u = heappop(queue)
            if result.distance[u] != cost:
                continue
            for v, eid in self.g.adj[u]:
                if self._relax(result, u, v, eid):
                    heappush(queue, (result.distance[v], v))
        return result

    def bellman_ford(self, source):
        result = self._start(source)
        for _ in self.g.vertices:
            changed = False
            for u in self.g.vertices:
                for v, eid in self.g.adj[u]:
                    if self._relax(result, u, v, eid):
                        changed = True
            if not changed:
                return result
        raise GraphError("negative cycle reachable from source")

    def dag_shortest_paths(self, source):
        result = self._start(source)
        for u in Traversal(self.g).topological():
            for v, eid in self.g.adj[u]:
                self._relax(result, u, v, eid)
        return result

    def _matrix(self):
        g = self.g
        matrix = [[inf] * g.n for _ in g.vertices]
        for u in g.vertices:
            matrix[u][u] = 0
            for v, eid in g.adj[u]:
                matrix[u][v] = min(matrix[u][v], g.edges[eid].weight)
        return matrix

    def floyd_warshall(self):
        g = self.g
        d = self._matrix()
        nxt = [[v if d[u][v] != inf else None for v in g.vertices] for u in g.vertices]
        for k in g.vertices:
            for i in g.vertices:
                if d[i][k] == inf:
                    continue
                for j in g.vertices:
                    if d[k][j] != inf and d[i][k] + d[k][j] < d[i][j]:
                        d[i][j] = d[i][k] + d[k][j]
                        nxt[i][j] = nxt[i][k]
        if any(d[u][u] < 0 for u in g.vertices):
            raise GraphError("negative cycle")
        return AllPairs(d, nxt)

    @staticmethod
    def _extend(left, right):
        indices = range(len(left))
        result = [[inf] * len(left) for _ in indices]
        for i in indices:
            for k in indices:
                if left[i][k] != inf:
                    for j in indices:
                        if right[k][j] != inf:
                            result[i][j] = min(result[i][j], left[i][k] + right[k][j])
        return result

    def _min_plus(self, square):
        base = d = self._matrix()
        span = 1
        # Include walks of n edges, so a negative cycle is visible on the diagonal.
        while span < self.g.n:
            d = self._extend(d, d if square else base)
            span = 2 * span if square else span + 1
        if any(d[u][u] < 0 for u in self.g.vertices):
            raise GraphError("negative cycle")
        return d

    def slow_apsp(self):
        return self._min_plus(False)

    def squared_apsp(self):
        return self._min_plus(True)

    def transitive_closure(self):
        g = self.g
        reach = [[False] * g.n for _ in g.vertices]
        for u in g.vertices:
            reach[u][u] = True
            for v, _ in g.adj[u]:
                reach[u][v] = True
        for k in g.vertices:
            for u in g.vertices:
                if reach[u][k]:
                    reach[u] = [a or b for a, b in zip(reach[u], reach[k])]
        return reach

    def johnson(self):
        g = self.g
        arcs = [(u, v, g.edges[eid].weight) for u in g.vertices for v, eid in g.adj[u]]
        augmented = DiGraph(g.n + 1, arcs + [(g.n, v, 0) for v in g.vertices])
        potential = ShortestPaths(augmented).bellman_ford(g.n).distance
        reweighted = DiGraph(g.n, [(u, v, w + potential[u] - potential[v]) for u, v, w in arcs])
        result = []
        for u in g.vertices:
            row = ShortestPaths(reweighted).dijkstra(u).distance
            result.append([d - potential[u] + potential[v] if d != inf else inf
                           for v, d in enumerate(row)])
        return result

    def difference_constraints(self):
        """Arc (u,v,w) means x[v] - x[u] <= w. Return feasible potentials."""
        g = self.g
        g.require_directed()
        edges = [(e.u, e.v, e.weight) for e in g.edges]
        edges.extend((g.n, v, 0) for v in g.vertices)
        return ShortestPaths(DiGraph(g.n + 1, edges)).bellman_ford(g.n).distance[:g.n]
