"""Cardinality matchings and the weighted perfect-matching subproblem."""
from collections import deque
from math import inf, lcm

from .model import Algorithm, GraphError
from .traversal import Traversal


class Matching(Algorithm):
    def _bipartite(self, layered):
        g = self.g
        sides = Traversal(g).bipartition()
        if sides is None:
            raise GraphError("requires a bipartite graph")
        left, _ = sides
        mate = [-1] * g.n
        selected = [-1] * g.n

        def augment(root, depth=None, limit=inf):
            # Each frame is a left vertex. The trail contains forward edges
            # chosen to reach the next frame via its right vertex's partner.
            frames = [(root, iter(g.adj[root]))]
            trail = []
            seen = {root}
            while frames:
                u, neighbors = frames[-1]
                for v, eid in neighbors:
                    child = mate[v]
                    if child == -1:
                        if depth is not None and depth[u] + 1 != limit:
                            continue
                        for a, b, edge in trail + [(u, v, eid)]:
                            mate[a], mate[b] = b, a
                            selected[a] = edge
                        return True
                    if child in seen:
                        continue
                    if depth is not None and depth[child] != depth[u] + 1:
                        continue
                    seen.add(child)
                    trail.append((u, v, eid))
                    frames.append((child, iter(g.adj[child])))
                    break
                else:
                    if depth is not None:
                        depth[u] = inf
                    frames.pop()
                    if trail:
                        trail.pop()
            return False

        if not layered:
            for u in left:
                augment(u)
        else:
            while True:
                depth = [inf] * g.n
                queue = deque(u for u in left if mate[u] < 0)
                for u in queue:
                    depth[u] = 0
                limit = inf
                while queue:
                    u = queue.popleft()
                    if depth[u] >= limit:
                        continue
                    for v, _ in g.adj[u]:
                        child = mate[v]
                        if child < 0:
                            limit = depth[u] + 1
                        elif depth[child] == inf:
                            depth[child] = depth[u] + 1
                            queue.append(child)
                if limit == inf:
                    break
                for u in left:
                    if mate[u] < 0:
                        augment(u, depth, limit)
        return [selected[u] for u in left if selected[u] >= 0]

    def hungarian(self):
        """Kuhn's unweighted bipartite augmenting-path algorithm."""
        return self._bipartite(False)

    def hopcroft_karp(self):
        return self._bipartite(True)

    def blossom(self):
        g = self.g
        g.require_undirected()
        mate = [-1] * g.n

        def augment(root):
            base = list(g.vertices)
            parent = [-1] * g.n
            outer = {root}
            queue = deque([root])

            def ancestors(v):
                while True:
                    v = base[v]
                    yield v
                    if mate[v] < 0:
                        return
                    v = parent[mate[v]]

            def mark_arm(v, stop, other, contracted):
                while base[v] != stop:
                    partner = mate[v]
                    contracted.update((base[v], base[partner]))
                    parent[v] = other
                    other = partner
                    v = parent[partner]

            while queue:
                u = queue.popleft()
                for v, _ in g.adj[u]:
                    if base[u] == base[v] or mate[u] == v:
                        continue
                    if v == root or (mate[v] >= 0 and parent[mate[v]] >= 0):
                        chain = set(ancestors(u))
                        stop = next(b for b in ancestors(v) if b in chain)
                        contracted = set()
                        mark_arm(u, stop, v, contracted)
                        mark_arm(v, stop, u, contracted)
                        for w in g.vertices:
                            if base[w] in contracted:
                                base[w] = stop
                                if w not in outer:
                                    outer.add(w)
                                    queue.append(w)
                    elif parent[v] < 0:
                        parent[v] = u
                        if mate[v] < 0:
                            while v >= 0:
                                p = parent[v]
                                old = mate[p]
                                mate[p], mate[v] = v, p
                                v = old
                            return
                        outer.add(mate[v])
                        queue.append(mate[v])

        for u in g.vertices:
            if mate[u] < 0:
                augment(u)
        return [next(eid for v, eid in g.adj[u] if v == mate[u])
                for u in g.vertices if u < mate[u]]

    def perfect_matching(self):
        ids = self.blossom()
        return ids if 2 * len(ids) == self.g.n else None

    def min_weight_perfect(self):
        """Weighted blossom via NetworkX; keep the cheapest parallel edge."""
        import networkx as nx

        g = self.g
        g.require_undirected()
        if g.n % 2:
            return None
        scale = 1
        for e in g.edges:
            scale = lcm(scale, e.weight.denominator)
        backend = nx.Graph()
        backend.add_nodes_from(g.vertices)
        for e in g.edges:
            if e.u == e.v:
                continue
            cost = int(e.weight * scale)
            current = backend.get_edge_data(e.u, e.v)
            if current is None or cost < current["weight"]:
                backend.add_edge(e.u, e.v, weight=cost, eid=e.id)
        pairs = nx.min_weight_matching(backend)
        if 2 * len(pairs) != g.n:
            return None
        return sorted(backend[u][v]["eid"] for u, v in pairs)
