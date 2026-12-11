"""Stable JSON interface shared by the CLI and the example-case runner."""
import argparse
import inspect
import json
import sys
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from fractions import Fraction
from math import inf
from pathlib import Path

from . import (Coloring, Connectivity, Covering, DiGraph, Graph, GraphError, GraphOperations,
               Matching, NetworkFlow, Planarity, Routes, ShortestPaths, SpanningTrees, Traversal)

GROUPS = {
    GraphOperations: "adjacency_matrix incidence_matrix induced_subgraph delete_edges complement intersection union disjoint_union join isomorphism",
    Traversal: "bfs dfs components is_tree bipartition blocks strong_orientation tarjan_scc topological condensation distance_metrics tournament_path tournament_king",
    Connectivity: "edge_connectivity vertex_connectivity",
    Matching: "hungarian hopcroft_karp blossom perfect_matching min_weight_perfect",
    ShortestPaths: "dijkstra bellman_ford dag_shortest_paths slow_apsp squared_apsp floyd_warshall johnson transitive_closure difference_constraints",
    SpanningTrees: "prim kruskal",
    Routes: "fleury hierholzer hamilton_path hamilton_cycle chinese_postman nearest_neighbor double_tree christofides",
    NetworkFlow: "ford_fulkerson edmonds_karp",
    Covering: "maximal_matching minimum_edge_cover edge_dominating_set vertex_cover independent_set dominating_set set_cover_domination",
    Coloring: "greedy_coloring bipartite_edge_coloring misra_gries",
    Planarity: "dmp face_coloring",
}
CATALOG = {name: cls for cls, names in GROUPS.items() for name in names.split()}


def descriptor():
    entries = []
    for name, cls in CATALOG.items():
        params = list(inspect.signature(getattr(cls, name)).parameters)[1:]
        entries.append({"algorithm": name, "class": cls.__name__, "params": params})
    return entries


def graph_from_json(data):
    if not isinstance(data, dict) or "n" not in data or set(data) - {"n", "edges", "directed"}:
        raise GraphError("graph needs n and optionally directed, edges")
    directed = data.get("directed", False)
    edges = data.get("edges", [])
    if type(directed) is not bool or not isinstance(edges, list):
        raise GraphError("directed must be boolean and edges must be a list")
    return (DiGraph if directed else Graph)(data["n"], edges)


def serialize(obj):
    if is_dataclass(obj):
        obj = asdict(obj)
    if isinstance(obj, Graph):
        obj = {"n": obj.n, "directed": obj.directed,
               "edges": [[e.u, e.v, e.weight] for e in obj.edges]}
    if isinstance(obj, dict):
        return {k: serialize(v) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [serialize(v) for v in obj]
    if isinstance(obj, Fraction):
        return obj.numerator if obj.denominator == 1 else str(obj)
    if obj == inf:
        return None
    return obj


def evaluate(case):
    if not isinstance(case, dict) or set(case) - {"algorithm", "graph", "params"}:
        raise GraphError("case needs algorithm, graph and optional params")
    name = case.get("algorithm")
    if not isinstance(name, str) or name not in CATALOG:
        raise GraphError(f"unknown algorithm: {name!r}")
    graph = graph_from_json(case.get("graph"))
    method = getattr(CATALOG[name](graph), name)
    params = case.get("params", {})
    if not isinstance(params, dict):
        raise GraphError("params must be an object")
    params = dict(params)
    if "other" in params:
        params["other"] = graph_from_json(params["other"])
    try:
        inspect.signature(method).bind(**params)
    except TypeError as exc:
        raise GraphError(str(exc)) from exc
    return {"algorithm": name, "result": serialize(method(**params))}


def read_json(path):
    data = sys.stdin.buffer.read().decode("utf-8-sig") if path == "-" else Path(path).read_text(encoding="utf-8-sig")
    return json.loads(data, parse_float=Decimal)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m graphkit")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="print JSON algorithm and parameter catalog")
    run = sub.add_parser("run", help="execute a UTF-8 JSON case")
    run.add_argument("case", help="file path, or - for stdin")
    args = parser.parse_args(argv)
    try:
        result = descriptor() if args.command == "list" else evaluate(read_json(args.case))
    except (GraphError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0
