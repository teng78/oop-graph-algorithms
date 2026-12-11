"""Object-oriented graph algorithms for the Graph Theory and Algorithms course."""
from .coloring import Coloring
from .cover import Covering
from .flow import Connectivity, NetworkFlow
from .matching import Matching
from .model import DiGraph, Edge, Graph, GraphError, Walk
from .operations import GraphOperations
from .paths import ShortestPaths
from .planar import Planarity
from .routes import Routes, SpanningTrees
from .traversal import Traversal

__all__ = ["Coloring", "Connectivity", "Covering", "DiGraph", "Edge", "Graph",
           "GraphError", "GraphOperations", "Matching", "NetworkFlow", "Planarity",
           "Routes", "ShortestPaths", "SpanningTrees", "Traversal", "Walk"]
