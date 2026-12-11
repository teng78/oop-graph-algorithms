import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from graphkit import DiGraph, Graph, GraphError, ShortestPaths, Traversal
from graphkit.cli import CATALOG, descriptor, evaluate

ROOT = Path(__file__).resolve().parents[1]


class InterfaceTests(unittest.TestCase):
    def test_every_registered_entry_accepts_a_json_case(self):
        single = {"n": 1}
        directed = {"n": 1, "directed": True}
        dag = {"n": 2, "directed": True, "edges": [[0,1,2]]}
        pair = {"n": 2, "edges": [[0,1,2]]}
        special = {name: dag for name in (
            "dag_shortest_paths topological tarjan_scc condensation difference_constraints "
            "ford_fulkerson edmonds_karp tournament_king tournament_path").split()}
        special["strong_orientation"] = single
        special["face_coloring"] = single
        values = {"source": 0, "sink": 1, "vertices": [1], "edges": [0], "other": pair}
        entries = descriptor()
        self.assertEqual(len(entries), len(CATALOG))
        for entry in entries:
            name = entry["algorithm"]
            with self.subTest(name=name):
                params = {k: values[k] for k in entry["params"]}
                result = evaluate({"algorithm": name, "graph": special.get(name, pair), "params": params})
                self.assertEqual(result["algorithm"], name)
                self.assertIn("result", json.loads(json.dumps(result, allow_nan=False)))
        self.assertEqual(evaluate({"algorithm":"tarjan_scc","graph":directed})["result"], [[0]])

    def test_stdin_json_and_invalid_requests(self):
        def cli(raw):
            return subprocess.run([sys.executable, "-m", "graphkit", "run", "-"], cwd=ROOT,
                                  input=raw, capture_output=True, encoding="utf8")
        proc = cli('{"algorithm":"bfs","graph":{"n":2},"params":{"source":0}}')
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["result"]["distance"], [0, None])
        cases = [None, {}, {"algorithm":"no_such_method","graph":{"n":2}},
                 {"algorithm":"dfs","graph":{"n":2}},
                 {"algorithm":"dfs","graph":{"n":2},"params":{"source":-1}},
                 {"algorithm":"dfs","graph":{"n":2},"params":{"source":True}},
                 {"algorithm":"prim","graph":{"n":2,"directed":"false"}},
                 {"algorithm":"prim","graph":{"n":2,"oops":1}},
                 {"algorithm":"prim","graph":{"n":2},"params":{"extra":1}},
                 {"algorithm":"prim","graph":{"n":1,"edges":[[0,0,"1/3"]]}}]
        for raw in ["{"] + [json.dumps(c) for c in cases]:
            with self.subTest(raw=raw):
                proc = cli(raw)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertIn("error", json.loads(proc.stderr))

    def test_missing_file_and_bom(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "case.json")
            cmd = [sys.executable, "-m", "graphkit", "run", str(path)]
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True)
            self.assertEqual(proc.returncode, 2)
            path.write_text('{"algorithm":"is_tree","graph":{"n":1}}',encoding="utf-8-sig")
            self.assertTrue(json.loads(subprocess.check_output(cmd, cwd=ROOT))["result"])

    def test_course_applications(self):
        g = DiGraph(4, [(0,1,3),(1,2,-4),(0,2,0),(2,3,2)])
        x = ShortestPaths(g).difference_constraints()
        self.assertTrue(all(x[e.v] - x[e.u] <= e.weight for e in g.edges))
        with self.assertRaises(GraphError):
            ShortestPaths(DiGraph(2, [(0,1,-1),(1,0,0)])).difference_constraints()
        result = Traversal(Graph(5, [(0,1),(1,2),(2,3),(3,4)])).distance_metrics()
        self.assertEqual((result["radius"], result["diameter"], result["center"]), (2, 4, [2]))
        tourney = DiGraph(4, [(0,1),(1,2),(2,0),(0,3),(3,1),(2,3)])
        solver = Traversal(tourney)
        path = solver.tournament_path()
        self.assertEqual(sorted(path), list(tourney.vertices))
        self.assertTrue(all(v in dict(tourney.adj[u]) for u,v in zip(path,path[1:])))
        self.assertLessEqual(max(solver.bfs(solver.tournament_king()).distance), 2)
        condensation = solver.condensation()
        self.assertEqual(len(condensation["components"]), 1)
        self.assertEqual(condensation["arcs"], [])
        with self.assertRaises(GraphError):
            Traversal(DiGraph(2, [(1,0),(0,1)])).tournament_path()
