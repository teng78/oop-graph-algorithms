"""Vertex coloring, bipartite divide-and-conquer and Vizing-fan edge coloring."""
from .matching import Matching
from .model import Algorithm, Graph, GraphError
from .traversal import Traversal


class Coloring(Algorithm):
    def greedy_coloring(self):
        g = self.g
        g.require_undirected()
        g.require_simple()
        colors = [0] * g.n
        for u in sorted(g.vertices, key=lambda u: -len(g.adj[u])):
            forbidden = {colors[v] for v, _ in g.adj[u]}
            c = 1
            while c in forbidden:
                c += 1
            colors[u] = c
        return colors

    def misra_gries(self):
        g = self.g
        g.require_undirected()
        g.require_simple()
        palette = range(1, max(map(len, g.adj), default=0) + 2)
        colors = [0] * len(g.edges)
        incident = [{} for _ in g.vertices]

        def clear(i):
            e, c = g.edges[i], colors[i]
            if c:
                del incident[e.u][c]
                del incident[e.v][c]
                colors[i] = 0

        def paint(i, c):
            e = g.edges[i]
            colors[i] = c
            incident[e.u][c] = incident[e.v][c] = i

        for edge in g.edges:
            u = edge.u
            fan = [(edge.v, edge.id)]
            used = {edge.v}
            while True:
                last = fan[-1][0]
                step = next(((v, i) for v, i in g.adj[u] if v not in used
                             and colors[i] and colors[i] not in incident[last]), None)
                if step is None:
                    break
                fan.append(step)
                used.add(step[0])

            c = next(color for color in palette if color not in incident[u])
            d = next(color for color in palette if color not in incident[fan[-1][0]])
            # Exchange c,d along the alternating path beginning at the fan center.
            v, wanted = u, d
            chain = []
            while wanted in incident[v]:
                i = incident[v][wanted]
                e = g.edges[i]
                chain.append((i, c if wanted == d else d))
                v = e.v if v == e.u else e.u
                wanted = c if wanted == d else d
            for i, _ in chain:
                clear(i)
            for i, color in chain:
                paint(i, color)

            stop = next(j for j, (v, _) in enumerate(fan) if d not in incident[v])
            prefix = [i for _, i in fan[:stop + 1]]
            rotated = [colors[i] for i in prefix[1:]] + [d]
            for i in prefix:
                clear(i)
            for i, color in zip(prefix, rotated):
                paint(i, color)
        return colors

    def bipartite_edge_coloring(self):
        g = self.g
        sides = Traversal(g).bipartition()
        if sides is None:
            raise GraphError("requires a bipartite graph")
        left = set(sides[0])
        colors = [0] * len(g.edges)

        def matching_touching(ids, required_side):
            eligible = [i for i in ids if g.edges[i].u in required_side or
                        g.edges[i].v in required_side]
            sub = Graph(g.n, [(g.edges[i].u, g.edges[i].v) for i in eligible])
            return {eligible[k] for k in Matching(sub).hopcroft_karp()}

        def maximum_degree_matching(ids, degree, delta):
            saturated = {u for u in g.vertices if degree[u] == delta}
            first = matching_touching(ids, saturated & left)
            second = matching_touching(ids, saturated - left)
            # Each alternating component offers a choice of two matchings.
            # Switch to the second wherever the first missed a required right end.
            covered = {u for i in first for u in (g.edges[i].u, g.edges[i].v)}
            adj = [[] for _ in g.vertices]
            for i in sorted(first ^ second):
                e = g.edges[i]
                adj[e.u].append((e.v, i))
                adj[e.v].append((e.u, i))
            missing = saturated - left - covered
            while missing:
                root = missing.pop()
                seen, stack, swap = {root}, [root], set()
                while stack:
                    for v, i in adj[stack.pop()]:
                        swap.add(i)
                        if v not in seen:
                            seen.add(v)
                            stack.append(v)
                missing.difference_update(seen)
                first.symmetric_difference_update(swap)
            return first

        def split_trails(ids, degree):
            adj = [[] for _ in g.vertices]
            for i in ids:
                e = g.edges[i]
                adj[e.u].append((e.v, i))
                adj[e.v].append((e.u, i))
            parts = ([], [])
            used = set()
            # An odd endpoint is used once. Remaining closed trails have even length.
            def take_trail(root):
                side, u = 0, root
                while degree[u]:
                    v, i = adj[u].pop()
                    if i in used:
                        continue
                    used.add(i)
                    degree[u] -= 1
                    degree[v] -= 1
                    parts[side].append(i)
                    side, u = 1 - side, v

            for root in g.vertices:
                if degree[root] % 2:
                    take_trail(root)
            for root in g.vertices:
                while degree[root]:
                    take_trail(root)
            return parts

        def divide(ids, first_color):
            if not ids:
                return
            degree = [0] * g.n
            for i in ids:
                degree[g.edges[i].u] += 1
                degree[g.edges[i].v] += 1
            delta = max(degree)
            if delta == 1:
                for i in ids:
                    colors[i] = first_color
                return
            if delta % 2:
                selected = maximum_degree_matching(ids, degree, delta)
                for i in selected:
                    colors[i] = first_color
                    degree[g.edges[i].u] -= 1
                    degree[g.edges[i].v] -= 1
                ids = [i for i in ids if i not in selected]
                first_color += 1
            a, b = split_trails(ids, degree)
            divide(a, first_color)
            divide(b, first_color + delta // 2)

        divide(list(range(len(g.edges))), 1)
        return colors
