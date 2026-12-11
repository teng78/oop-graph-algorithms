"""Independent, covering and dominating sets from chapter 8."""
from .matching import Matching
from .model import Algorithm, GraphError


class Covering(Algorithm):
    def _check(self):
        self.g.require_undirected()
        self.g.require_simple()

    def maximal_matching(self):
        self._check()
        matched, ids = set(), []
        for e in self.g.edges:
            if e.u not in matched and e.v not in matched:
                matched.update((e.u, e.v))
                ids.append(e.id)
        return ids

    def minimum_edge_cover(self):
        self._check()
        if any(not row for row in self.g.adj):
            raise GraphError("edge cover requires no isolated vertices")
        ids = Matching(self.g).blossom()
        covered = {v for i in ids for v in (self.g.edges[i].u, self.g.edges[i].v)}
        for v in self.g.vertices:
            if v not in covered:
                u, i = self.g.adj[v][0]
                ids.append(i)
                covered.update((u, v))
        return ids

    def edge_dominating_set(self):
        return self.maximal_matching()

    def vertex_cover(self):
        cover = set()
        for i in self.maximal_matching():
            e = self.g.edges[i]
            cover.update((e.u, e.v))
        return sorted(cover)

    def _residual_greedy(self, prefer_high):
        self._check()
        adj = [{v for v, _ in row} for row in self.g.adj]
        active, result = set(self.g.vertices), []
        degree = [len(row) for row in adj]
        while active:
            if prefer_high:
                v = min(active, key=lambda u: (-degree[u], u))
            else:
                v = min(active, key=lambda u: (degree[u], u))
            result.append(v)
            removed = {v} | (adj[v] & active)
            active.difference_update(removed)
            for w in removed:
                for u in adj[w]:
                    degree[u] -= 1
        return result

    def independent_set(self):
        return self._residual_greedy(False)

    def dominating_set(self):
        """Textbook 8.5: restrict future candidates to undominated vertices."""
        return self._residual_greedy(True)

    def set_cover_domination(self):
        """Greedy set cover on all closed neighborhoods, with H_(Delta+1) bound."""
        self._check()
        closed = [{u} | {v for v, _ in row} for u, row in enumerate(self.g.adj)]
        uncovered, result = set(self.g.vertices), []
        while uncovered:
            u = max(self.g.vertices, key=lambda v: len(closed[v] & uncovered))
            result.append(u)
            uncovered.difference_update(closed[u])
        return result
