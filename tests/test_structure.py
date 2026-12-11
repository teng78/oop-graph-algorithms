import random
import unittest
from itertools import combinations

import networkx as nx

from graphkit import (Connectivity, DiGraph, Graph, GraphError, GraphOperations,
                      Traversal)


class GraphTests(unittest.TestCase):
    def test_representation_and_input_checks(self):
        g = Graph(3, [(0, 0), (0, 1), (1, 0)])
        self.assertEqual(g.adjacency_matrix(), [[2, 2, 0], [2, 0, 0], [0, 0, 0]])
        self.assertEqual(g.incidence_matrix(), [[2, 1, 1], [0, 1, 1], [0, 0, 0]])
        self.assertEqual(DiGraph(2, [(1, 0), (1, 1)]).incidence_matrix(), [[1, 0], [-1, 0]])
        for n, edges in [(True, []), (-1, []), (1, [(-1, 0)]), (1, [(0, 1)]),
                         (1, [(0, 0, float("nan"))]), (1, [(0, 0, True)])]:
            with self.subTest(n=n, edges=edges), self.assertRaises(GraphError):
                Graph(n, edges)

    def test_graph_algebra(self):
        g = Graph(4, [(0, 1, 9), (1, 2), (2, 3)])
        op = GraphOperations(g)
        h = Graph(3, [(1, 0), (1, 2), (0, 2)])
        self.assertEqual(len(op.complement().edges), 3)
        self.assertEqual(len(op.union(h).edges), 4)
        self.assertEqual(len(op.intersection(h).edges), 2)
        self.assertEqual(op.disjoint_union(h).n, 7)
        self.assertEqual(len(op.join(h).edges), 18)
        self.assertEqual(op.induced_subgraph([1, 0]).edges[0].weight, 9)
        self.assertEqual(op.induced_subgraph([1, 0]).edges[0].v, 0)
        self.assertEqual(len(op.delete_edges([0, 2]).edges), 1)
        self.assertEqual(len(g.edges), 3)
        with self.assertRaises(GraphError):
            op.induced_subgraph([1, 1])
        self.assertIsNone(op.isomorphism(h))
        k = Graph(4, [(1, 3), (0, 2), (2, 1)])
        perm = op.isomorphism(k)
        self.assertIsNotNone(perm)
        for e in g.edges:
            self.assertIn(perm[e.v], dict(k.adj[perm[e.u]]))
        self.assertIsNone(GraphOperations(Graph(4, [(0, 1), (0, 2), (0, 3)])).isomorphism(k))

    def test_search_trees_and_components(self):
        g = Graph(6, [(0, 1), (0, 2), (1, 3), (3, 2), (4, 5)])
        s = Traversal(g)
        self.assertEqual(s.bfs(0).order, [0, 1, 2, 3])
        self.assertEqual(s.dfs(0).order, [0, 1, 3, 2])
        self.assertEqual(s.bfs(0).path_to(3), [0, 1, 3])
        self.assertEqual(s.bfs(0).path_to(4), [])
        self.assertEqual(s.components(), [[0, 1, 2, 3], [4, 5]])
        left, right = map(set, s.bipartition())
        self.assertTrue(all((e.u in left) != (e.v in left) for e in g.edges))
        self.assertEqual(left | right, set(g.vertices))
        self.assertIsNone(Traversal(Graph(1, [(0, 0)])).bipartition())
        self.assertFalse(s.is_tree())
        self.assertTrue(Traversal(Graph(1)).is_tree())
        self.assertFalse(Traversal(Graph(0)).is_tree())

    def test_root_blocks_and_parallel_edges(self):
        g = Graph(7, [(0, 1), (1, 2), (2, 0), (0, 3), (0, 3), (0, 4), (4, 4)])
        result = Traversal(g).blocks()
        self.assertEqual(result["articulation"], [0])
        self.assertEqual(result["isolates"], [5, 6])
        self.assertEqual(result["bridges"], [5])
        self.assertEqual({frozenset(b) for b in result["blocks"]},
                         set(map(frozenset, [[0, 1, 2], [3, 4], [5], [6]])))

    def test_orientation_scc_topology(self):
        g = Graph(4, [(0, 1), (1, 2), (2, 0), (0, 3), (0, 3)])
        arcs = Traversal(g).strong_orientation()
        self.assertEqual(len(Traversal(DiGraph(g.n, arcs)).tarjan_scc()), 1)
        for edge, arc in zip(g.edges, arcs):
            self.assertEqual(set(arc), {edge.u, edge.v})
        with self.assertRaises(GraphError):
            Traversal(Graph(2, [(0, 1)])).strong_orientation()
        arcs = [(0, 1), (1, 0), (1, 2), (2, 3), (3, 2), (3, 4)]
        graph = DiGraph(6, arcs)
        self.assertEqual({frozenset(b) for b in Traversal(graph).tarjan_scc()},
                         set(map(frozenset, [[0, 1], [2, 3], [4], [5]])))
        with self.assertRaises(GraphError):
            Traversal(graph).topological()
        self.assertEqual(Traversal(DiGraph(3, [(2, 1), (1, 0)])).topological(), [2, 1, 0])

    def test_deep_dfs_is_iterative(self):
        n = 2000
        edges = [(v, v+1) for v in range(n-1)]
        self.assertEqual(len(Traversal(Graph(n, edges)).blocks()["bridges"]), n-1)
        self.assertEqual(len(Traversal(DiGraph(n, edges)).tarjan_scc()), n)

    def test_connectivity_against_reference(self):
        rng = random.Random(731)
        for n in range(2, 8):
            for _ in range(9):
                edges = [p for p in combinations(range(n), 2) if rng.random() < .55]
                g = Graph(n, edges)
                ref = nx.Graph()
                ref.add_nodes_from(g.vertices)
                ref.add_edges_from(edges)
                solver = Connectivity(g)
                self.assertEqual(solver.edge_connectivity(), nx.edge_connectivity(ref))
                self.assertEqual(solver.vertex_connectivity(), nx.node_connectivity(ref))
