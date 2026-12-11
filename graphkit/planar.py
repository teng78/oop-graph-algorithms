"""DMP path addition on blocks, with a combinatorial embedding certificate."""
from collections import deque

from .model import Algorithm, GraphError
from .traversal import Traversal


class Planarity(Algorithm):
    @staticmethod
    def _path(adj, start, targets, interior):
        queue, parent = deque([start]), {start: None}
        while queue:
            u = queue.popleft()
            for v in adj[u]:
                if v in parent:
                    continue
                parent[v] = u
                if v in targets:
                    path = [v]
                    while path[-1] != start:
                        path.append(parent[path[-1]])
                    return path[::-1]
                if v in interior:
                    queue.append(v)
        raise RuntimeError("block fragment has no ear")

    def _block_faces(self, ids):
        g = self.g
        first = g.edges[ids[0]]
        if len(ids) == 1:
            return [[first.u, first.v]]
        adj, edge_id = {}, {}
        for i in ids:
            e = g.edges[i]
            adj.setdefault(e.u, []).append(e.v)
            adj.setdefault(e.v, []).append(e.u)
            edge_id[e.u, e.v] = edge_id[e.v, e.u] = i
        # Find a cycle through the first edge.
        without = {u: neighbors.copy() for u, neighbors in adj.items()}
        without[first.u].remove(first.v)
        without[first.v].remove(first.u)
        cycle = self._path(without, first.u, {first.v}, adj)
        faces = [cycle, cycle[::-1]]
        embedded = set(cycle)
        remaining = set(ids)
        for u, v in zip(cycle, cycle[1:] + cycle[:1]):
            remaining.remove(edge_id[u, v])

        while remaining:
            # A fragment is either one chord or one component outside H
            # together with all its attachment vertices in H.
            fragments = []
            for i in sorted(remaining):
                e = g.edges[i]
                if e.u in embedded and e.v in embedded:
                    fragments.append(({e.u, e.v}, set(), [e.u, e.v]))
            seen = set(embedded)
            for root in adj:
                if root in seen:
                    continue
                part, attachments = [root], set()
                seen.add(root)
                for u in part:
                    for v in adj[u]:
                        if v in embedded:
                            attachments.add(v)
                        elif v not in seen:
                            seen.add(v)
                            part.append(v)
                fragments.append((attachments, set(part), None))

            boundaries = [set(f) for f in faces]
            best = None
            for attachments, inside, chord in fragments:
                choices = [j for j, f in enumerate(boundaries) if attachments <= f]
                if not choices:
                    return None
                if best is None or len(choices) < best[0]:
                    best = (len(choices), choices[0], attachments, inside, chord)
            _, face, attachments, inside, path = best
            if path is None:
                a = min(attachments)
                # The first step must enter this fragment, even if two
                # attachments also share a chord belonging to another fragment.
                fragment_adj = {u: adj[u] for u in inside}
                fragment_adj[a] = [v for v in adj[a] if v in inside]
                path = self._path(fragment_adj, a, attachments - {a}, inside)
            old = faces[face]
            k = old.index(path[0])
            old = old[k:] + old[:k]
            k = old.index(path[-1])
            faces[face] = old[:k+1] + path[1:-1][::-1]
            faces.append(path + old[k+1:])
            embedded.update(path)
            for u, v in zip(path, path[1:]):
                remaining.remove(edge_id[u, v])
        return faces

    def dmp(self):
        g = self.g
        g.require_undirected()
        g.require_simple()
        rotation = [[] for _ in g.vertices]
        for ids in Traversal(g).blocks()["blocks"]:
            faces = self._block_faces(ids)
            if faces is None:
                return {"planar": False, "rotation": None, "faces": None, "dual_edges": None}
            successor = {}
            for face in faces:
                for j, v in enumerate(face):
                    successor.setdefault(v, {})[face[j-1]] = face[(j+1) % len(face)]
            # Concatenating cyclic orders at a cut vertex places each block
            # inside a single wedge of the preceding ones.
            for v, around in successor.items():
                w = start = next(iter(around))
                while True:
                    rotation[v].append(w)
                    w = around[w]
                    if w == start:
                        break

        turn = [{v: row[(i+1) % len(row)] for i, v in enumerate(row)} for row in rotation]
        faces = [[]]  # face 0 is shared by the outsides of disconnected components
        dart_face = {}
        for part in Traversal(g).components():
            first = True
            if not g.adj[part[0]]:
                faces[0].append([part[0]])
            for u in part:
                for v in rotation[u]:
                    if (u, v) in dart_face:
                        continue
                    face = 0 if first else len(faces)
                    if not first:
                        faces.append([])
                    first = False
                    a, b, boundary = u, v, []
                    while (a, b) not in dart_face:
                        dart_face[a, b] = face
                        boundary.append(a)
                        a, b = b, turn[b][a]
                    faces[face].append(boundary)
        dual = [[dart_face[e.u, e.v], dart_face[e.v, e.u]] for e in g.edges]
        return {"planar": True, "rotation": rotation, "faces": faces, "dual_edges": dual}

    def face_coloring(self):
        result = self.dmp()
        if not result["planar"]:
            raise GraphError("requires a planar graph")
        adj = [set() for _ in result["faces"]]
        for a, b in result["dual_edges"]:
            if a != b:
                adj[a].add(b)
                adj[b].add(a)
        colors = [0] * len(adj)

        def choices():
            def priority(v):
                used = {colors[u] for u in adj[v] if colors[u]}
                return len(used), len(adj[v])
            v = max((u for u, color in enumerate(colors) if not color), key=priority)
            forbidden = {colors[u] for u in adj[v]}
            return v, iter(c for c in range(1, 5) if c not in forbidden)

        stack = [choices()]
        while stack:
            v, available = stack[-1]
            c = next(available, None)
            if c is None:
                colors[v] = 0
                stack.pop()
            else:
                colors[v] = c
                if len(stack) == len(adj):
                    return {"faces": result["faces"], "colors": colors}
                stack.append(choices())
        raise RuntimeError("invalid planar dual")
