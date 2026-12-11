"""Chapter 1 graph operations. Transformations always construct a new graph."""
from itertools import combinations

from .model import Algorithm, Graph, GraphError


class GraphOperations(Algorithm):
    def adjacency_matrix(self):
        return self.g.adjacency_matrix()

    def incidence_matrix(self):
        return self.g.incidence_matrix()

    def induced_subgraph(self, vertices):
        if not isinstance(vertices, (tuple, list)):
            raise GraphError("vertices must be a list")
        index = {self.g.vertex(v): i for i, v in enumerate(vertices)}
        if len(index) != len(vertices):
            raise GraphError("vertices must be distinct")
        edges = [(index[e.u], index[e.v], e.weight) for e in self.g.edges
                 if e.u in index and e.v in index]
        return type(self.g)(len(vertices), edges)

    def delete_edges(self, edges):
        if not isinstance(edges, (tuple, list)) or any(type(i) is not int or
                not 0 <= i < len(self.g.edges) for i in edges):
            raise GraphError("edges must be a list of valid edge IDs")
        removed = set(edges)
        return type(self.g)(self.g.n, [(e.u, e.v, e.weight) for e in self.g.edges
                                       if e.id not in removed])

    def complement(self):
        g = self.g
        g.require_undirected()
        g.require_simple()
        present = {tuple(sorted((e.u, e.v))) for e in g.edges}
        return Graph(g.n, [pair for pair in combinations(g.vertices, 2) if pair not in present])

    def _combine(self, other, intersect):
        g = self.g
        for graph in (g, other):
            graph.require_undirected()
            graph.require_simple()
        a, b = ({tuple(sorted((e.u, e.v))) for e in graph.edges} for graph in (g, other))
        if intersect:
            return Graph(min(g.n, other.n), sorted(a & b))
        return Graph(max(g.n, other.n), sorted(a | b))

    def intersection(self, other):
        return self._combine(other, True)

    def union(self, other):
        return self._combine(other, False)

    def disjoint_union(self, other):
        g = self.g
        if g.directed != other.directed:
            raise GraphError("graph directions must match")
        edges = [(e.u, e.v, e.weight) for e in g.edges]
        edges.extend((g.n+e.u, g.n+e.v, e.weight) for e in other.edges)
        return type(g)(g.n+other.n, edges)

    def join(self, other):
        self.g.require_undirected()
        combined = self.disjoint_union(other)
        edges = [(e.u, e.v, e.weight) for e in combined.edges]
        edges.extend((u, self.g.n+v) for u in self.g.vertices for v in other.vertices)
        return Graph(combined.n, edges)

    def isomorphism(self, other):
        """Unweighted isomorphism with loops and edge multiplicities."""
        g = self.g
        if g.n != other.n or len(g.edges) != len(other.edges) or g.directed != other.directed:
            return None
        a, b = g.adjacency_matrix(), other.adjacency_matrix()
        def signatures(matrix):
            return [(sum(row), sum(col), row[i]) for i, (row, col)
                    in enumerate(zip(matrix, zip(*matrix)))]
        sig_a, sig_b = signatures(a), signatures(b)
        options = [[j for j in g.vertices if sig_a[i] == sig_b[j]] for i in g.vertices]
        order = sorted(g.vertices, key=lambda u: len(options[u]))
        mapping, used = {}, set()

        if not order:
            return []
        stack = [iter(options[order[0]])]
        while stack:
            u = order[len(stack)-1]
            for v in stack[-1]:
                if v in used or any((a[u][p], a[p][u]) != (b[v][q], b[q][v])
                                    for p, q in mapping.items()):
                    continue
                mapping[u] = v
                used.add(v)
                if len(stack) == g.n:
                    return [mapping[i] for i in g.vertices]
                stack.append(iter(options[order[len(stack)]]))
                break
            else:
                stack.pop()
                if stack:
                    used.remove(mapping.pop(order[len(stack)-1]))
        return None
