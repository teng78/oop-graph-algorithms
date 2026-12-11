"""Euler trails, spanning forests, Hamiltonian search and weighted tours."""
from heapq import heappop, heappush
from itertools import combinations

from .model import Algorithm, DisjointSet, Graph, GraphError, Walk
from .matching import Matching
from .paths import ShortestPaths
from .traversal import Traversal


class SpanningTrees(Algorithm):
    def kruskal(self):
        g = self.g
        g.require_undirected()
        sets = DisjointSet(g.n)
        ids = [e.id for e in sorted(g.edges, key=lambda e: e.weight) if sets.union(e.u, e.v)]
        return {"edges": ids, "weight": sum(g.edges[i].weight for i in ids)}

    def prim(self):
        g = self.g
        g.require_undirected()
        seen, ids = set(), []
        for root in g.vertices:
            if root in seen:
                continue
            heap = [(0, -1, root)]
            while heap:
                _, eid, u = heappop(heap)
                if u in seen:
                    continue
                seen.add(u)
                if eid >= 0:
                    ids.append(eid)
                for v, i in g.adj[u]:
                    if v not in seen:
                        heappush(heap, (g.edges[i].weight, i, v))
        return {"edges": ids, "weight": sum(g.edges[i].weight for i in ids)}


class Routes(Algorithm):
    def _euler_start(self):
        g = self.g
        g.require_undirected()
        odd = [u for u in g.vertices if len(g.adj[u]) % 2]
        if len(odd) not in (0, 2):
            raise GraphError("Euler trail requires zero or two odd degrees")
        active = [u for u in g.vertices if g.adj[u]]
        if active and len(Traversal(g).dfs(active[0]).order) != len(active):
            raise GraphError("edges are in disconnected components")
        return next(iter(odd or active or g.vertices), None)

    def _walk(self, vertices, edges):
        return Walk(vertices, edges, sum(self.g.edges[i].weight for i in edges))

    def hierholzer(self):
        g = self.g
        start = self._euler_start()
        if start is None:
            return self._walk([], [])
        adj = [iter(row) for row in g.adj]
        stack = [(start, -1)]
        used, vertices, edges = set(), [], []
        while stack:
            u, incoming = stack[-1]
            for v, eid in adj[u]:
                if eid not in used:
                    used.add(eid)
                    stack.append((v, eid))
                    break
            else:
                stack.pop()
                vertices.append(u)
                if incoming >= 0:
                    edges.append(incoming)
        return self._walk(vertices[::-1], edges[::-1])

    def fleury(self):
        g = self.g
        u = self._euler_start()
        vertices = [] if u is None else [u]
        remaining = dict.fromkeys(range(len(g.edges)))
        path = []
        while remaining:
            candidates = [(v, i) for v, i in g.adj[u] if i in remaining]
            if len(candidates) > 1:
                ids = list(remaining)
                residual = Graph(g.n, [(g.edges[i].u, g.edges[i].v) for i in ids])
                bridges = {ids[j] for j in Traversal(residual).blocks()["bridges"]}
                safe = [(v, i) for v, i in candidates if i not in bridges]
                if safe:
                    candidates = safe
            u, eid = candidates[0]
            vertices.append(u)
            path.append(eid)
            del remaining[eid]
        return self._walk(vertices, path)

    def _hamilton(self, cycle):
        g = self.g
        g.require_undirected()
        g.require_simple()
        if cycle and g.n < 3:
            return None
        if not g.n:
            return self._walk([], [])
        for root in ([0] if cycle else g.vertices):
            path, edges, seen = [root], [], {root}
            frames = [iter(g.adj[root])]
            while frames:
                if len(path) == g.n:
                    if not cycle:
                        return self._walk(path, edges)
                    close = next((i for v, i in g.adj[path[-1]] if v == root), None)
                    if close is not None:
                        return self._walk(path + [root], edges + [close])
                for v, eid in frames[-1]:
                    if v not in seen:
                        seen.add(v)
                        path.append(v)
                        edges.append(eid)
                        frames.append(iter(g.adj[v]))
                        break
                else:
                    frames.pop()
                    seen.remove(path.pop())
                    if edges:
                        edges.pop()
        return None

    def hamilton_path(self):
        return self._hamilton(False)

    def hamilton_cycle(self):
        return self._hamilton(True)

    def chinese_postman(self):
        g = self.g
        g.require_undirected()
        if any(e.weight < 0 for e in g.edges):
            raise GraphError("postman requires nonnegative weights")
        if g.n and len(Traversal(g).components()) != 1:
            raise GraphError("postman requires a connected graph")
        odd = [u for u in g.vertices if len(g.adj[u]) % 2]
        paths = [ShortestPaths(g).dijkstra(u) for u in odd]
        closure = Graph(len(odd), [(i, j, paths[i].distance[odd[j]])
                                    for i, j in combinations(range(len(odd)), 2)])
        original = list(range(len(g.edges)))
        for eid in Matching(closure).min_weight_perfect():
            e = closure.edges[eid]
            original.extend(paths[e.u].path_to(odd[e.v]).edges)
        augmented = Graph(g.n, [(g.edges[i].u, g.edges[i].v) for i in original])
        tour = Routes(augmented).hierholzer()
        return self._walk(tour.vertices, [original[i] for i in tour.edges])

    def _metric(self):
        g = self.g
        g.require_undirected()
        g.require_simple()
        if len(g.edges) != g.n * (g.n - 1) // 2 or any(e.weight < 0 for e in g.edges):
            raise GraphError("metric TSP requires a complete nonnegative graph")
        weights = [[0] * g.n for _ in g.vertices]
        ids = [[None] * g.n for _ in g.vertices]
        for e in g.edges:
            weights[e.u][e.v] = weights[e.v][e.u] = e.weight
            ids[e.u][e.v] = ids[e.v][e.u] = e.id
        for i, j in combinations(g.vertices, 2):
            if any(weights[i][k] + weights[k][j] < weights[i][j] for k in g.vertices):
                raise GraphError("triangle inequality violated")
        return weights, ids

    def _tour(self, order, ids):
        if len(order) < 2:
            return self._walk(order, [])
        route = order + [order[0]]
        return self._walk(route, [ids[u][v] for u, v in zip(route, route[1:])])

    def nearest_neighbor(self):
        weights, ids = self._metric()
        if not self.g.n:
            return self._tour([], ids)
        order = [0]
        rest = set(range(1, self.g.n))
        while rest:
            u = min(rest, key=lambda v: (weights[order[-1]][v], v))
            order.append(u)
            rest.remove(u)
        return self._tour(order, ids)

    def _tree_tour(self, pair_odd):
        _, ids = self._metric()
        g = self.g
        tree_ids = SpanningTrees(g).kruskal()["edges"]
        pairs = [(g.edges[i].u, g.edges[i].v) for i in tree_ids]
        if pair_odd:
            tree = Graph(g.n, pairs)
            odd = [u for u in g.vertices if len(tree.adj[u]) % 2]
            sub = Graph(len(odd), [(a, b, g.edges[ids[odd[a]][odd[b]]].weight)
                                   for a, b in combinations(range(len(odd)), 2)])
            for i in Matching(sub).min_weight_perfect():
                e = sub.edges[i]
                pairs.append((odd[e.u], odd[e.v]))
        else:
            pairs = pairs * 2
        walk = Routes(Graph(g.n, pairs)).hierholzer()
        return self._tour(list(dict.fromkeys(walk.vertices)), ids)

    def double_tree(self):
        return self._tree_tour(False)

    def christofides(self):
        return self._tree_tour(True)
