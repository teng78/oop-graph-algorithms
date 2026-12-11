import random
import unittest
from fractions import Fraction
from itertools import combinations
from math import inf

from graphkit import DiGraph, Graph, GraphError, NetworkFlow, ShortestPaths


class ShortestPathTests(unittest.TestCase):
    def test_unreachable_and_parallel(self):
        g = DiGraph(5, [(0, 1, 6), (0, 1, 0.1), (1, 2, .2), (0, 2, 1), (2, 3, 0)])
        paths = ShortestPaths(g).dijkstra(0)
        self.assertEqual(paths.distance, [0, Fraction(1,10), Fraction(3,10), Fraction(3,10), inf])
        self.assertEqual(paths.path_to(3).edges, [1, 2, 4])
        self.assertIsNone(paths.path_to(4))
        self.assertEqual(paths.path_to(0).vertices, [0])
        solver = ShortestPaths(g)
        self.assertEqual(solver.floyd_warshall().path(0, 3), [0, 1, 2, 3])
        self.assertEqual(solver.floyd_warshall().path(3, 0), [])
        self.assertTrue(solver.transitive_closure()[0][3])
        self.assertFalse(solver.transitive_closure()[3][0])

    def test_negative_cycles(self):
        solver = ShortestPaths(DiGraph(4, [(0, 1, 1), (2, 3, -1), (3, 2, 0)]))
        self.assertEqual(solver.bellman_ford(0).distance, [0, 1, inf, inf])
        for method in [solver.floyd_warshall, solver.johnson, solver.slow_apsp,
                       solver.squared_apsp, lambda: solver.bellman_ford(2),
                       lambda: solver.dijkstra(0), lambda: solver.dag_shortest_paths(0)]:
            with self.subTest(method=method), self.assertRaises(GraphError):
                method()
        with self.assertRaises(GraphError):
            ShortestPaths(Graph(2, [(0, 1, -1)])).bellman_ford(0)

    def test_all_pairs_against_single_source(self):
        rng = random.Random(304)
        for n in range(1, 9):
            h = [rng.randrange(-8, 9) for _ in range(n)]
            edges = [(u, v, rng.randrange(5) + h[v] - h[u]) for u in range(n)
                     for v in range(n) if u != v and rng.random() < .47]
            solver = ShortestPaths(DiGraph(n, edges))
            exact = [solver.bellman_ford(s).distance for s in range(n)]
            fw = solver.floyd_warshall()
            for method in (solver.slow_apsp, solver.squared_apsp, solver.johnson):
                self.assertEqual(method(), exact)
            self.assertEqual(fw.distance, exact)
            weights = {(u, v): w for u, v, w in edges}
            for u in range(n):
                for v in range(n):
                    path = fw.path(u, v)
                    if exact[u][v] != inf:
                        self.assertEqual((path[0], path[-1]), (u, v))
                        self.assertEqual(sum(weights[x, y] for x, y in zip(path, path[1:])), exact[u][v])
            dag = ShortestPaths(DiGraph(n, [(u,v,w) for u,v,w in edges if u < v]))
            for u in range(n):
                self.assertEqual(dag.dag_shortest_paths(u).distance, dag.bellman_ford(u).distance)


class FlowTests(unittest.TestCase):
    def certify(self, g, flow, s, t):
        balance = [0] * g.n
        for e, f in zip(g.edges, flow.edge_flow, strict=True):
            self.assertTrue(0 <= f <= e.weight)
            balance[e.u] -= f
            balance[e.v] += f
        expected = [0] * g.n
        expected[s], expected[t] = -flow.value, flow.value
        self.assertEqual(balance, expected)
        side = set(flow.source_side)
        self.assertIn(s, side)
        self.assertNotIn(t, side)
        self.assertEqual(sum(e.weight for e in g.edges if e.u in side and e.v not in side),
                         flow.value)

    def test_cancellation_parallel_antiparallel(self):
        g = DiGraph(4, [(0,1,2),(1,2,1),(2,3,1),(0,2,1),(1,3,3),(2,1,1),(0,1,1),(0,0,8)])
        for algorithm in [NetworkFlow(g).edmonds_karp, NetworkFlow(g).ford_fulkerson]:
            f = algorithm(0, 3)
            self.assertEqual(f.value, 4)
            self.certify(g, f, 0, 3)
        decimal = DiGraph(3, [(0, 1, .3), (1, 2, .3), (0, 2, .1)])
        for solve in (NetworkFlow(decimal).ford_fulkerson, NetworkFlow(decimal).edmonds_karp):
            result = solve(0, 2)
            self.assertEqual(result.value, Fraction(2, 5))
            self.certify(decimal, result, 0, 2)

    def test_exhaustive_cut_oracle(self):
        rng = random.Random(940)
        for n in range(2, 9):
            g = DiGraph(n, [(rng.randrange(n), rng.randrange(n), rng.randrange(7))
                            for _ in range(3*n)])
            cuts = [{0, *c} for k in range(n-1) for c in combinations(range(1, n-1), k)]
            expected = min(sum(e.weight for e in g.edges if e.u in c and e.v not in c) for c in cuts)
            for method in (NetworkFlow(g).edmonds_karp, NetworkFlow(g).ford_fulkerson):
                flow = method(0, n-1)
                self.assertEqual(flow.value, expected)
                self.certify(g, flow, 0, n-1)

    def test_invalid_flow(self):
        for g, s, t in [(Graph(2),0,1), (DiGraph(1),0,0), (DiGraph(2,[(0,1,-1)]),0,1)]:
            with self.assertRaises(GraphError):
                NetworkFlow(g).edmonds_karp(s,t)
