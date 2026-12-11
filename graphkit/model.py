"""Graph storage and shared algorithm contracts."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


class GraphError(ValueError):
    """The graph, an argument or an algorithm precondition is invalid."""


def weight(value):
    if type(value) is int:
        return value
    if not isinstance(value, (float, Fraction, Decimal)):
        raise GraphError("edge weight must be a finite number")
    try:
        number = Fraction(str(value))
    except (ValueError, ZeroDivisionError) as exc:
        raise GraphError("edge weight must be finite") from exc
    return number.numerator if number.denominator == 1 else number


@dataclass(frozen=True)
class Edge:
    id: int
    u: int
    v: int
    weight: int | Fraction


class Graph:
    """An undirected adjacency list. IDs follow vertex/edge input order."""
    directed = False

    def __init__(self, n, edges=()):
        if type(n) is not int or n < 0:
            raise GraphError("n must be a nonnegative integer")
        self._n = n
        adj = [[] for _ in range(n)]
        built = []
        for i, raw in enumerate(edges):
            if not isinstance(raw, (list, tuple)) or len(raw) not in (2, 3):
                raise GraphError("expected edge [u,v] or [u,v,weight]")
            u, v = raw[:2]
            self.vertex(u)
            self.vertex(v)
            built.append(Edge(i, u, v, weight(raw[2]) if len(raw) == 3 else 1))
            adj[u].append((v, i))
            if not self.directed:
                adj[v].append((u, i))
        self._edges = tuple(built)
        self._adj = tuple(tuple(row) for row in adj)

    @property
    def n(self):
        return self._n

    @property
    def vertices(self):
        return range(self.n)

    @property
    def edges(self):
        return self._edges

    @property
    def adj(self):
        return self._adj

    def vertex(self, v):
        if type(v) is not int or not 0 <= v < self.n:
            raise GraphError(f"vertex {v!r} outside 0..{self.n - 1}")
        return v

    def require_undirected(self):
        if self.directed:
            raise GraphError("requires an undirected graph")

    def require_directed(self):
        if not self.directed:
            raise GraphError("requires a directed graph")

    def require_simple(self):
        seen = set()
        for e in self.edges:
            key = (e.u, e.v) if self.directed else tuple(sorted((e.u, e.v)))
            if e.u == e.v or key in seen:
                raise GraphError("requires a simple graph (no loops or parallel edges)")
            seen.add(key)

    def adjacency_matrix(self):
        """Multiplicity; each undirected loop contributes two on the diagonal."""
        matrix = [[0] * self.n for _ in self.vertices]
        for u in self.vertices:
            for v, _ in self.adj[u]:
                matrix[u][v] += 1
        return matrix

    def incidence_matrix(self):
        matrix = [[0] * len(self.edges) for _ in self.vertices]
        for e in self.edges:
            matrix[e.u][e.id] += -1 if self.directed else 1
            matrix[e.v][e.id] += 1
        return matrix


class DiGraph(Graph):
    """Directed graph; adjacency stores outgoing arcs."""
    directed = True


class Algorithm:
    def __init__(self, graph: Graph):
        self.g = graph


@dataclass
class Walk:
    vertices: list
    edges: list
    cost: int | Fraction


class DisjointSet:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, v):
        while v != self.parent[v]:
            self.parent[v] = self.parent[self.parent[v]]
            v = self.parent[v]
        return v

    def union(self, u, v):
        u, v = self.find(u), self.find(v)
        if u == v:
            return False
        if self.size[u] < self.size[v]:
            u, v = v, u
        self.parent[v] = u
        self.size[u] += self.size[v]
        return True
