import random
import unittest
from itertools import combinations

import networkx as nx

from graphkit import Coloring, Covering, Graph, GraphError, Matching, Planarity, Traversal


class CoverTests(unittest.TestCase):
    def test_approximation_witnesses(self):
        rng = random.Random(133)
        for n in range(1, 9):
            for _ in range(8):
                g = Graph(n, [p for p in combinations(range(n),2) if rng.random() < .45])
                solver = Covering(g)
                vertices = set(g.vertices)
                subsets = [set(c) for k in range(n+1) for c in combinations(g.vertices,k)]
                ends = [{e.u,e.v} for e in g.edges]
                opt_cover = min(len(s) for s in subsets if all(s & e for e in ends))
                cover = set(solver.vertex_cover())
                self.assertTrue(all(e & cover for e in ends))
                self.assertLessEqual(len(cover), 2*opt_cover)
                independent = set(solver.independent_set())
                self.assertFalse(any(e <= independent for e in ends))
                self.assertTrue(all(independent & set(dict(g.adj[v])) for v in vertices-independent))
                closed = [{v} | set(dict(g.adj[v])) for v in g.vertices]
                opt_dom = min(len(s) for s in subsets if all(s & row for row in closed))
                for method in (solver.dominating_set, solver.set_cover_domination):
                    self.assertTrue(all(set(method()) & row for row in closed))
                harmonic = sum(1/i for i in range(1,max(map(len,closed))+1))
                self.assertLessEqual(len(solver.set_cover_domination()), harmonic*opt_dom + 1e-10)
                ids = solver.edge_dominating_set()
                self.assertEqual(ids, solver.maximal_matching())
                selected = [ends[i] for i in ids]
                self.assertTrue(all(any(e & f for f in selected) for e in ends))
                self.assertEqual(sum(map(len, selected)), len(set().union(*selected)))
                if all(g.adj):
                    edges = solver.minimum_edge_cover()
                    self.assertEqual(set.union(*(ends[i] for i in edges)), vertices)
                    self.assertEqual(len(edges), n - len(Matching(g).blossom()))
                else:
                    with self.assertRaises(GraphError):
                        solver.minimum_edge_cover()

    def test_two_domination_rules_differ(self):
        # Twelve hubs, each with ten private leaves, share one central neighbor.
        k, d = 12, 10
        edges = [(0, h+1) for h in range(k)]
        edges += [(h+1, 1+k+h*d+j) for h in range(k) for j in range(d)]
        solver = Covering(Graph(1+k+k*d, edges))
        self.assertEqual(len(solver.dominating_set()), 121)
        self.assertEqual(len(solver.set_cover_domination()), 13)


class ColorPlanarTests(unittest.TestCase):
    def proper_edges(self, g, colors, upper):
        self.assertEqual(len(colors), len(g.edges))
        self.assertTrue(all(1 <= c <= upper for c in colors))
        for row in g.adj:
            self.assertEqual(len({colors[i] for _, i in row}), len(row))

    def test_atlas_through_seven_vertices(self):
        # Every unlabelled simple graph through order seven, including K5 and K3,3.
        for ref in nx.graph_atlas_g():
            g = Graph(len(ref), list(ref.edges))
            with self.subTest(n=g.n, edges=list(ref.edges)):
                delta = max(map(len,g.adj), default=0)
                solver = Coloring(g)
                vertex = solver.greedy_coloring()
                self.assertTrue(all(vertex[e.u] != vertex[e.v] for e in g.edges))
                self.proper_edges(g, solver.misra_gries(), delta+1)
                if nx.is_bipartite(ref):
                    self.proper_edges(g, solver.bipartite_edge_coloring(), delta)
                cert = Planarity(g).dmp()
                self.assertEqual(cert["planar"], nx.check_planarity(ref)[0])
                if cert["planar"]:
                    self.check_embedding(g, cert)

    def check_embedding(self, g, cert):
        parts = Traversal(g).components()
        self.assertEqual(g.n - len(g.edges) + len(cert["faces"]), 1+len(parts))
        darts = []
        for face in cert["faces"]:
            for boundary in face:
                if len(boundary) > 1:
                    darts.extend(zip(boundary, boundary[1:]+boundary[:1]))
        expected = [(u,v) for u in g.vertices for v,_ in g.adj[u]]
        self.assertCountEqual(darts, expected)
        for u, around in enumerate(cert["rotation"]):
            self.assertCountEqual(around, [v for v,_ in g.adj[u]])
        self.assertEqual(len(cert["dual_edges"]),len(g.edges))

    def test_bipartite_large_degree_and_parallel_edges(self):
        rng = random.Random(710)
        for _ in range(50):
            edges = [(rng.randrange(8), rng.randrange(8,17)) for _ in range(65)]
            g = Graph(17,edges)
            self.proper_edges(g, Coloring(g).bipartite_edge_coloring(), max(map(len,g.adj)))

    def test_four_faces_bridges_and_subdivisions(self):
        # K4 needs four face colors. A bridge borders the same face twice.
        g = Graph(8, list(combinations(range(4),2))+[(0,4),(5,6)])
        cert = Planarity(g).dmp()
        self.check_embedding(g, cert)
        result = Planarity(g).face_coloring()
        self.assertEqual(set(result["colors"]), {1,2,3,4})
        for a,b in cert["dual_edges"]:
            if a != b:
                self.assertNotEqual(result["colors"][a],result["colors"][b])
        edges = [(u,v) for u in range(3) for v in range(3,6)]
        edges.remove((0,3))
        g = Graph(7,edges+[(0,6),(6,3)])
        self.assertFalse(Planarity(g).dmp()["planar"])
        with self.assertRaises(GraphError):
            Planarity(g).face_coloring()
