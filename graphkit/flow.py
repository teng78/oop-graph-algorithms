"""Residual edges retain original IDs, including parallel and antiparallel arcs."""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations

from .model import Algorithm, DiGraph, GraphError


@dataclass
class Flow:
    value: int | Fraction
    edge_flow: list
    source_side: list


class NetworkFlow(Algorithm):
    def _solve(self, source, sink, bfs):
        g = self.g
        g.require_directed()
        g.vertex(source)
        g.vertex(sink)
        if source == sink:
            raise GraphError("source and sink must differ")
        if any(e.weight < 0 for e in g.edges):
            raise GraphError("capacities must be nonnegative")
        residual = [[] for _ in g.vertices]
        for e in g.edges:
            residual[e.u].append((e.v, e.id, 1))
            residual[e.v].append((e.u, e.id, -1))
        flow = [0] * len(g.edges)
        value = 0
        while True:
            parent = {source: None}
            frames = deque([(source, iter(residual[source]))])
            while frames and sink not in parent:
                u, neighbors = frames[0] if bfs else frames[-1]
                for v, eid, sign in neighbors:
                    cap = g.edges[eid].weight - flow[eid] if sign == 1 else flow[eid]
                    if cap and v not in parent:
                        parent[v] = (u, eid, sign, cap)
                        frames.append((v, iter(residual[v])))
                        if not bfs or v == sink:
                            break
                else:
                    if bfs:
                        frames.popleft()
                    else:
                        frames.pop()
            if sink not in parent:
                return Flow(value, flow, sorted(parent))
            path = []
            v = sink
            while v != source:
                u, eid, sign, cap = parent[v]
                path.append((eid, sign, cap))
                v = u
            delta = min(cap for _, _, cap in path)
            for eid, sign, _ in path:
                flow[eid] += sign * delta
            value += delta

    def ford_fulkerson(self, source, sink):
        return self._solve(source, sink, False)

    def edmonds_karp(self, source, sink):
        return self._solve(source, sink, True)


class Connectivity(Algorithm):
    def edge_connectivity(self):
        g = self.g
        g.require_undirected()
        if g.n < 2:
            return 0
        arcs = [(u, v, 1) for u in g.vertices for v, _ in g.adj[u] if u != v]
        solver = NetworkFlow(DiGraph(g.n, arcs))
        return min(solver.edmonds_karp(0, t).value for t in range(1, g.n))

    def vertex_connectivity(self):
        g = self.g
        g.require_undirected()
        if g.n < 2:
            return 0
        neighbors = [{v for v, _ in g.adj[u] if v != u} for u in g.vertices]
        arcs = [(2*u, 2*u+1, 1) for u in g.vertices]
        arcs.extend((2*u+1, 2*v, g.n) for u in g.vertices for v in neighbors[u])
        solver = NetworkFlow(DiGraph(2*g.n, arcs))
        best = g.n - 1
        for u, v in combinations(g.vertices, 2):
            if v not in neighbors[u]:
                best = min(best, solver.edmonds_karp(2*u+1, 2*v).value)
        return best
