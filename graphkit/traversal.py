"""Search trees, block decomposition, orientation and directed components."""
from collections import deque
from dataclasses import dataclass

from .model import Algorithm, GraphError


@dataclass
class SearchTree:
    order: list
    parent: list
    distance: list

    def path_to(self, v):
        if type(v) is not int or not 0 <= v < len(self.parent):
            raise GraphError("invalid target")
        if self.distance[v] is None:
            return []
        path = [v]
        while self.parent[v] is not None:
            v = self.parent[v]
            path.append(v)
        return path[::-1]


class Traversal(Algorithm):
    def _search(self, source, depth_first):
        g = self.g
        g.vertex(source)
        parent = [None] * g.n
        distance = [None] * g.n
        distance[source] = 0
        order = [source]
        # A frame retains the neighbor iterator while a DFS child is explored.
        frames = deque([(source, iter(g.adj[source]))])
        while frames:
            u, neighbors = frames[-1] if depth_first else frames[0]
            for v, _ in neighbors:
                if distance[v] is None:
                    parent[v] = u
                    distance[v] = distance[u] + 1
                    order.append(v)
                    frames.append((v, iter(g.adj[v])))
                    if depth_first:
                        break
            else:
                if depth_first:
                    frames.pop()
                else:
                    frames.popleft()
        return SearchTree(order, parent, distance)

    def bfs(self, source):
        return self._search(source, False)

    def dfs(self, source):
        return self._search(source, True)

    def components(self):
        g = self.g
        g.require_undirected()
        seen = set()
        result = []
        for root in g.vertices:
            if root in seen:
                continue
            seen.add(root)
            part = [root]
            for u in part:
                for v, _ in g.adj[u]:
                    if v not in seen:
                        seen.add(v)
                        part.append(v)
            result.append(part)
        return result

    def is_tree(self):
        g = self.g
        g.require_undirected()
        return len(g.edges) == g.n - 1 and len(self.components()) == 1

    def bipartition(self):
        """DFS over every component; None certifies a same-side conflict."""
        g = self.g
        g.require_undirected()
        side = [-1] * g.n
        for root in g.vertices:
            if side[root] != -1:
                continue
            side[root] = 0
            stack = [root]
            while stack:
                u = stack.pop()
                for v, _ in g.adj[u]:
                    if side[v] == side[u]:
                        return None
                    if side[v] == -1:
                        side[v] = 1 - side[u]
                        stack.append(v)
        return [[v for v in g.vertices if side[v] == i] for i in (0, 1)]

    def blocks(self):
        """Iterative low-link DFS; blocks list edge IDs and isolates separately."""
        g = self.g
        g.require_undirected()
        discovery = [-1] * g.n
        low = [0] * g.n
        parent_edge = [-1] * g.n
        children = [0] * g.n
        cuts, loops = set(), set()
        bridges, blocks, isolates = [], [], []
        time = 0
        for root in g.vertices:
            if discovery[root] >= 0:
                continue
            discovery[root] = low[root] = time
            time += 1
            pending = []
            stack = [(root, iter(g.adj[root]))]
            if not g.adj[root]:
                isolates.append(root)
            while stack:
                u, neighbors = stack[-1]
                for v, eid in neighbors:
                    if u == v:
                        if eid not in loops:
                            loops.add(eid)
                            blocks.append([eid])
                    elif discovery[v] < 0:
                        pending.append(eid)
                        children[u] += 1
                        parent_edge[v] = eid
                        discovery[v] = low[v] = time
                        time += 1
                        stack.append((v, iter(g.adj[v])))
                        break
                    elif eid != parent_edge[u] and discovery[v] < discovery[u]:
                        low[u] = min(low[u], discovery[v])
                        pending.append(eid)
                else:
                    stack.pop()
                    if not stack:
                        if children[u] > 1:
                            cuts.add(u)
                        continue
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if low[u] > discovery[p]:
                        bridges.append(parent_edge[u])
                    if low[u] >= discovery[p]:
                        if p != root:
                            cuts.add(p)
                        block = [pending.pop()]
                        while block[-1] != parent_edge[u]:
                            block.append(pending.pop())
                        blocks.append(block)
        return {"articulation": sorted(cuts), "bridges": bridges,
                "blocks": blocks, "isolates": isolates}

    def strong_orientation(self):
        g = self.g
        g.require_undirected()
        if not g.n:
            return []
        tree = self.dfs(0)
        if len(tree.order) != g.n or self.blocks()["bridges"]:
            raise GraphError("strong orientation requires a connected bridgeless graph")
        rank = {v: i for i, v in enumerate(tree.order)}
        arcs = []
        oriented_children = set()
        for e in g.edges:
            u, v = sorted((e.u, e.v), key=rank.get)
            if tree.parent[v] == u and v not in oriented_children:
                oriented_children.add(v)
                arcs.append([u, v])
            else:
                arcs.append([v, u])
        return arcs

    def tarjan_scc(self):
        g = self.g
        g.require_directed()
        index = [-1] * g.n
        low = [0] * g.n
        active = set()
        pending, result = [], []
        time = 0
        for root in g.vertices:
            if index[root] >= 0:
                continue
            frames = [(root, iter(g.adj[root]))]
            index[root] = low[root] = time
            time += 1
            pending.append(root)
            active.add(root)
            while frames:
                u, neighbors = frames[-1]
                for v, _ in neighbors:
                    if index[v] < 0:
                        index[v] = low[v] = time
                        time += 1
                        pending.append(v)
                        active.add(v)
                        frames.append((v, iter(g.adj[v])))
                        break
                    if v in active:
                        low[u] = min(low[u], index[v])
                else:
                    frames.pop()
                    if frames:
                        p = frames[-1][0]
                        low[p] = min(low[p], low[u])
                    if low[u] == index[u]:
                        part = []
                        while True:
                            v = pending.pop()
                            active.remove(v)
                            part.append(v)
                            if v == u:
                                break
                        result.append(part)
        return result

    def topological(self):
        g = self.g
        g.require_directed()
        degree = [0] * g.n
        for e in g.edges:
            degree[e.v] += 1
        order = [v for v in g.vertices if degree[v] == 0]
        for u in order:
            for v, _ in g.adj[u]:
                degree[v] -= 1
                if degree[v] == 0:
                    order.append(v)
        if len(order) != g.n:
            raise GraphError("directed cycle")
        return order

    def condensation(self):
        parts = self.tarjan_scc()
        label = {v: i for i, part in enumerate(parts) for v in part}
        arcs = {(label[e.u], label[e.v]) for e in self.g.edges if label[e.u] != label[e.v]}
        return {"components": parts, "arcs": sorted(arcs)}

    def distance_metrics(self):
        """Hop-count eccentricities on a connected, nonempty undirected graph."""
        self.g.require_undirected()
        if not self.g.n or len(self.components()) != 1:
            raise GraphError("distance metrics require a nonempty connected graph")
        ecc = [max(self.bfs(u).distance) for u in self.g.vertices]
        radius, diameter = min(ecc), max(ecc)
        return {"eccentricity": ecc, "radius": radius, "diameter": diameter,
                "center": [v for v in self.g.vertices if ecc[v] == radius],
                "periphery": [v for v in self.g.vertices if ecc[v] == diameter]}

    def _tournament(self):
        g = self.g
        g.require_directed()
        pairs = {tuple(sorted((e.u, e.v))) for e in g.edges}
        if (any(e.u == e.v for e in g.edges) or len(pairs) != len(g.edges)
                or len(pairs) != g.n * (g.n-1) // 2):
            raise GraphError("requires a tournament")

    def tournament_path(self):
        self._tournament()
        path = []
        for u in self.g.vertices:
            wins = {v for v, _ in self.g.adj[u]}
            i = next((i for i, v in enumerate(path) if v in wins), len(path))
            path.insert(i, u)
        return path

    def tournament_king(self):
        self._tournament()
        return max(self.g.vertices, key=lambda u: len(self.g.adj[u]), default=None)
