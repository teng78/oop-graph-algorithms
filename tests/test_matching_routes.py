import random
import unittest
from functools import lru_cache
from itertools import combinations, permutations

from graphkit import Graph, GraphError, Matching, Routes, SpanningTrees, Traversal


def matching_oracle(g):
    @lru_cache(None)
    def best(remaining):
        if not remaining:
            return 0
        u, *tail = remaining
        size = best(tuple(tail))
        for v, _ in g.adj[u]:
            if v in tail:
                size = max(size, 1 + best(tuple(w for w in tail if w != v)))
        return size
    return best(tuple(g.vertices))


class MatchingTests(unittest.TestCase):
    def test_odd_cycles_and_bipartite_matchings(self):
        rng = random.Random(620)
        for n in range(1, 11):
            for bipartite in (True, False):
                for _ in range(8):
                    edges = [p for p in combinations(range(n), 2) if rng.random() < .5
                             and (not bipartite or p[0] % 2 != p[1] % 2)]
                    g = Graph(n, edges)
                    solver = Matching(g)
                    oracle = matching_oracle(g)
                    methods = [solver.blossom]
                    if bipartite:
                        methods += [solver.hungarian, solver.hopcroft_karp]
                    for method in methods:
                        ids = method()
                        ends = {v for i in ids for v in (g.edges[i].u, g.edges[i].v)}
                        self.assertEqual(len(ends), 2 * len(ids))
                        self.assertEqual(len(ids), oracle)
                    self.assertEqual(solver.perfect_matching() is not None, 2*oracle == n)
        triangle = Matching(Graph(3, [(0,1), (1,2), (2,0)]))
        with self.assertRaises(GraphError):
            triangle.hopcroft_karp()

    def test_weighted_matching(self):
        g = Graph(4, [(0,1,4), (2,3,-2), (0,2,1.2), (1,3,0.2), (0,2,4), (0,0,-7)])
        self.assertEqual(Matching(g).min_weight_perfect(), [2,3])
        self.assertIsNone(Matching(Graph(4, [(0,1)])).min_weight_perfect())
        self.assertEqual(Matching(Graph(0)).min_weight_perfect(), [])


class RouteTests(unittest.TestCase):
    def check_walk(self, g, walk):
        self.assertEqual(len(walk.vertices), len(walk.edges)+1)
        for u, v, i in zip(walk.vertices, walk.vertices[1:], walk.edges):
            self.assertEqual({u, v}, {g.edges[i].u, g.edges[i].v})
        self.assertEqual(walk.cost, sum(g.edges[i].weight for i in walk.edges))

    def test_euler_multigraph_and_open_trails(self):
        for g in [Graph(4, [(0,1),(0,1),(0,0),(1,2)]),
                  Graph(3, [(0,1),(0,1),(1,1),(1,2),(1,2)]), Graph(1)]:
            for method in (Routes(g).hierholzer, Routes(g).fleury):
                walk = method()
                self.check_walk(g, walk)
                self.assertEqual(sorted(walk.edges), list(range(len(g.edges))))
        for g in (Graph(4, [(0,1),(2,3)]), Graph(4, [(0,1),(0,2),(0,3)])):
            for method in (Routes(g).hierholzer, Routes(g).fleury):
                with self.assertRaises(GraphError):
                    method()
        self.assertEqual(Routes(Graph(0)).hierholzer().vertices, [])

    def test_hamilton_and_postman(self):
        path = Graph(4, [(0,1,5), (1,2,0), (2,3,7)])
        walk = Routes(path).hamilton_path()
        self.check_walk(path, walk)
        self.assertEqual(len(set(walk.vertices)), 4)
        self.assertIsNone(Routes(path).hamilton_cycle())
        cycle = Graph(4, [(0,1),(1,2),(2,3),(3,0)])
        self.check_walk(cycle, Routes(cycle).hamilton_cycle())
        self.assertIsNone(Routes(Graph(4, [(0,1),(0,2),(0,3)])).hamilton_path())
        g = Graph(5, [(0,1,3),(0,2,2),(0,3,5),(0,4,1),(0,1,1),(0,1,7)])
        tour = Routes(g).chinese_postman()
        self.check_walk(g, tour)
        self.assertEqual(tour.vertices[0], tour.vertices[-1])
        self.assertEqual(set(tour.edges), set(range(len(g.edges))))
        self.assertEqual(tour.cost, 19 + 1+2+5+1)
        with self.assertRaises(GraphError):
            Routes(Graph(2)).chinese_postman()

    def test_mst_exhaustive(self):
        g = Graph(5, [(0,1,2),(0,1,0),(1,2,-4),(2,3,1),(3,4,2),(0,4,5),(1,3,4),(0,0,-99)])
        optimum = min(sum(g.edges[i].weight for i in ids)
                      for ids in combinations(range(len(g.edges)), g.n-1)
                      if Traversal(Graph(g.n, [(g.edges[i].u,g.edges[i].v) for i in ids])).is_tree())
        for method in [SpanningTrees(g).prim, SpanningTrees(g).kruskal]:
            result = method()
            self.assertEqual(result["weight"], optimum)
            self.assertEqual(len(result["edges"]), g.n-1)
        g = Graph(5, [(0,2,1),(1,3,-1)])
        self.assertEqual(SpanningTrees(g).prim()["weight"], 0)
        self.assertEqual(len(SpanningTrees(g).kruskal()["edges"]), 2)

    def test_metric_tsp_ratios_against_exact_tours(self):
        rng = random.Random(81)
        for n in range(3, 9):
            points = [(rng.randrange(20), rng.randrange(20)) for _ in range(n)]
            def weight(u, v):
                return sum(abs(a-b) for a,b in zip(points[u],points[v]))
            g = Graph(n, [(i,j,weight(i,j)) for i,j in combinations(range(n),2)])
            opt = min(sum(weight(a,b) for a,b in zip((0,)+p, p+(0,)))
                      for p in permutations(range(1,n)))
            methods = [(Routes(g).christofides, 1.5), (Routes(g).double_tree, 2),
                       (Routes(g).nearest_neighbor, ((n-1).bit_length()+1)/2)]
            for method, ratio in methods:
                tour = method()
                self.check_walk(g, tour)
                self.assertEqual(tour.vertices[0], tour.vertices[-1])
                self.assertEqual(sorted(tour.vertices[:-1]), list(g.vertices))
                self.assertLessEqual(tour.cost, ratio*opt)
        with self.assertRaises(GraphError):
            Routes(Graph(3, [(0,1,1),(1,2,1),(0,2,4)])).christofides()
