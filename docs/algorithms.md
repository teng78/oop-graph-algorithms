# 算法索引

调用形式为 `求解器(图对象).方法名(参数)`。CLI 使用相同方法名，在 `params` 中按名称提供参数。下文的顶点、边和弧都从 0 编号，Δ 为最大度，n 为顶点数，m 为边数。时间界按一次数值运算为常数估算。有理数的分子、分母特别大时，还需计入大整数运算代价。

## 教材算法号与实现

| 教材 | 算法和子过程 | 本库实现 |
| --- | --- | --- |
| 2.1–2.3 | DFS、DFSCV、BFS | `Traversal.dfs`、`blocks`、`bfs` |
| 3.1–3.3 | DFSBpt、Fleury、Hierholzer | `Traversal.bipartition`、`Routes.fleury`、`hierholzer` |
| 4.1、第 4.2 节 | DFSBlk、门格尔定理的网络流转化 | `Traversal.blocks`、`Connectivity` 的两个方法 |
| 5.1–5.2 | 匈牙利算法及 DFS 增广路 | `Matching.hungarian` |
| 5.3–5.6 | Hopcroft–Karp，初始化、BFS 分层、最短增广路集合 | `Matching.hopcroft_karp`。子过程位于同一类的 `_bipartite` |
| 第 5.1.2、5.2 节 | 一般图花收缩、完美匹配 | `Matching.blossom`、`perfect_matching` |
| 6.1–6.3 | Dijkstra、Prim、Kruskal | `ShortestPaths.dijkstra`、`SpanningTrees.prim`、`kruskal` |
| 6.4 | Edmonds–Johnson 无向中国邮递员 | `Routes.chinese_postman` |
| 6.5–6.6 | 最近邻、Christofides–Serdyukov | `Routes.nearest_neighbor`、`christofides` |
| 7.1–7.3 | DFS 强定向、Tarjan 及其 DFS 子过程 | `Traversal.strong_orientation`、`tarjan_scc` |
| 7.4 | Ford–Fulkerson | `NetworkFlow.ford_fulkerson` |
| 8.1–8.2 | 最小边覆盖、极大边独立集和近似边支配 | `Covering.minimum_edge_cover`、`maximal_matching`、`edge_dominating_set` |
| 8.3–8.5 | 点独立、点覆盖、点支配近似 | `Covering.independent_set`、`vertex_cover`、`dominating_set` |
| 9.1–9.3 | DCEC、覆盖全部最大度点的匹配、欧拉划分 | `Coloring.bipartite_edge_coloring` 内部提取匹配并交替划分迹 |
| 9.4–9.5 | Misra–Gries、降度序贪心点染色 | `Coloring.misra_gries`、`greedy_coloring` |
| 10.1、第 10.2 节 | DMP、面与对偶图 | `Planarity.dmp`、`face_coloring` |

## 输入及返回契约

### 图表示与运算

`Graph(n, edges)` 构造无向图，`DiGraph(n, edges)` 构造有向图。`g.vertices` 是顶点范围，`g.edges[i]` 是含 `id,u,v,weight` 的边，`g.adj[u]` 中每项为 `(邻点, 边号)`。无向自环保存两项，因此度数等于邻接表长度。有向邻接表只列出弧。方法均属于 [GraphOperations](../graphkit/operations.py)。

| 方法 | 返回值与输入条件 |
| --- | --- |
| `adjacency_matrix()` | n×n 的重数矩阵。无向自环在对角线上贡献 2，有向自环贡献 1。 |
| `incidence_matrix()` | n×m 的点边关联矩阵。无向边两端各计 1，自环计 2。有向弧尾计 −1、弧头计 +1，自环的列为 0。 |
| `induced_subgraph(vertices)` | 保留指定的互异顶点及其间所有边。按给定顶点顺序重新从 0 编号。可用于删除顶点。 |
| `delete_edges(edges)` | 删除给定原边号，保留全部顶点。 |
| `complement()` | 简单无向图的无权补图。 |
| `intersection(other)`、`union(other)` | 简单无向图按同号顶点求交或并。顶点集分别为两者交或并，共有端点对视作同一条边，结果边权统一为 1。 |
| `disjoint_union(other)`、`join(other)` | 不交并要求两图方向相同，第二图顶点整体增加第一图的阶。联在无向不交并上再添加两侧所有跨边，跨边权为 1。 |
| `isomorphism(other)` | 返回映射数组，第 i 项为 i 在第二张图中的对应顶点。比较方向、自环和重数，忽略权重。无映射返回 `null`。最坏阶乘级搜索，用于小图。 |

变换返回新图，并按结果中的边顺序重新编号。CLI 将结果图编码为 `{n,directed,edges}`，可直接用作另一次调用的 `graph`。邻接矩阵用 O(n²+m) 时间，关联矩阵用 O(nm+n+m) 时间。补图需枚举顶点对，联需生成全部跨边。

### 遍历、连通度和有向图

| 方法 | 返回值与输入条件 |
| --- | --- |
| `Traversal.bfs(source)`、`dfs(source)` | 支持两种方向。返回 `order,parent,distance`。BFS 的距离为最少边数，DFS 的距离为搜索树深度。不可达顶点的父节点与距离均为 `null`。Python 结果的 `path_to(v)` 返回树路径，不可达时为 `[]`。 |
| `components()`、`is_tree()` | 无向图的顶点分组、树判定。空图的分组为 `[]`，单顶点无边图是树。 |
| `bipartition()` | 无向图的两个顶点列表，允许孤立点。有奇圈或自环返回 `null`。 |
| `blocks()` | `articulation` 为割点号，`bridges` 为桥的边号，`blocks` 是按边号划分的块，`isolates` 单列孤立顶点。桥和自环各自成块，两条平行边可在同一块。 |
| `strong_orientation()` | 连通无桥无向图，按原边号顺序输出 `[尾,头]`。有桥或非空图不连通时报错。 |
| `tarjan_scc()`、`condensation()` | 有向图的强连通分支。前者返回分支顶点列表。后者另返回去重的分支间弧，分支编号对应 `components` 下标。 |
| `topological()` | 有向无环图的顶点序，存在有向圈时报错。 |
| `distance_metrics()` | 非空连通无向图，忽略权重。返回 `eccentricity,radius,diameter,center,periphery`。 |
| `tournament_path()`、`tournament_king()` | 每对不同顶点间恰有一条定向弧。用插入法给出哈密尔顿路，或输出一个两步可到达全图的王。空竞赛图分别返回 `[]` 与 `null`。 |
| `Connectivity.edge_connectivity()`、`vertex_connectivity()` | 无向图，分别按单位边容量和拆点归约到最大流，返回整数。非连通图取 0，阶至多 1 取 0，完全简单图的点连通度取 n−1。 |

BFS/DFS、二分判定、Tarjan 和拓扑排序为 O(n+m)。求块的低链遍历为 O(n+m)，返回割点时另行排序。全图距离指标为 O(n(n+m))。竞赛图插入与校验为 O(n²)。边连通度固定一端做 n−1 次流，点连通度最多做 n(n−1)/2 次拆点网络上的流。实现见 [traversal.py](../graphkit/traversal.py) 和 [flow.py](../graphkit/flow.py)。

### 路径与生成树

| 方法 | 返回值与输入条件 |
| --- | --- |
| `ShortestPaths.dijkstra(source)` | 所有边权非负。二叉堆，允许同一顶点有多个候选堆项，O((n+m) log(m+2))。 |
| `bellman_ford(source)` | 可含负权，检测从源点可达的负圈。最多 n 轮扫描顶点及弧，O(n(n+m))。 |
| `dag_shortest_paths(source)` | 有向无环图，允许负权，按拓扑序松弛，O(n+m)。 |
| `difference_constraints()` | 弧 (u,v,w) 表示 x[v]−x[u]≤w。加超级源跑 Bellman–Ford，返回一组可行势。不可行时报负圈。 |
| `floyd_warshall()` | 返回 `distance`、`next_vertex` 两个矩阵。Python 的 `path(u,v)` 可重建路径。时间 O(n³)。 |
| `slow_apsp()`、`squared_apsp()` | 返回全对距离矩阵。两者分别按一条边扩展或按步数翻倍做 min-plus 矩阵乘法，时间 O(n⁴) 或 O(n³ log(n+1))。 |
| `johnson()` | 加超级源、求势、重新赋权，再对每个顶点运行 Dijkstra。返回全对距离矩阵。 |
| `transitive_closure()` | 布尔 Warshall，返回可达矩阵，包含长度为 0 的路，O(n³)。 |
| `SpanningTrees.prim()`、`kruskal()` | 无向图，允许负权、平行边、孤立点。返回 `{edges,weight}`，不连通时给最小生成森林。Prim 使用堆，Kruskal 按权重排序、用并查集合并，时间分别为 O((n+m) log(m+2))、O(n+m log(m+2))。 |

三个单源最短路都返回 `distance,parent,parent_edge`，Python 的 `path_to(v)` 返回 `Walk` 或 `None`。Python 用 `math.inf` 表示不可达距离，JSON 用 `null`。全对加权最短路只要图中存在负圈就报错。源码见 [paths.py](../graphkit/paths.py) 和 [routes.py](../graphkit/routes.py)。

### 匹配、欧拉迹和旅行商

| 方法 | 返回值与输入条件 |
| --- | --- |
| `Matching.hungarian()`、`hopcroft_karp()` | 二分图的最大基数匹配，返回边号数组。自动为各连通分支二分。匈牙利入口使用无权 Kuhn 增广路。Hopcroft–Karp 仅沿当轮最短增广路分层搜索。 |
| `blossom()`、`perfect_matching()` | 一般无向图的最大基数匹配使用 Edmonds 花收缩和增广。完美匹配在所有点饱和时返回边号数组，否则返回 `null`。 |
| `min_weight_perfect()` | 一般无向图的最小权完美匹配，无解返回 `null`。平行边只保留最轻者，自环不参与匹配。将有理数权重按公分母放大为整数后调用 NetworkX 的带权花算法。 |
| `Routes.fleury()`、`hierholzer()` | 非零度顶点连通且奇度点数为 0 或 2。支持平行边和自环。有两个奇度点时返回开迹。无边时返回单顶点平凡迹，空图返回空迹。 |
| `hamilton_path()`、`hamilton_cycle()` | 简单无向图的精确回溯。无解返回 `null`。圈至少有 3 个顶点。用显式栈枚举简单路径，适合小图。 |
| `chinese_postman()` | 连通无向非负权图的最短闭合邮路。对奇度点构造距离闭包、求最小权完美匹配，把匹配对应的原最短路加倍后求欧拉回路。输出可能多次经过同一原边号。 |
| `nearest_neighbor()`、`double_tree()`、`christofides()` | 度量 TSP 的三个构造算法，都从 0 开始或将 0 作为欧拉回路起点。n≥2 时首尾同点。单顶点图返回 `[0]`、代价 0。分别使用最近邻、MST 加倍、奇度点最小权完美匹配。 |

路线统一返回 `{vertices,edges,cost}`。Fleury 每步可能重求桥，预计教学规模使用。Hierholzer 为 O(n+m)。Kuhn 的扫描为 O(n(n+m))，分层匹配的标准界为 O((n+m)√n)。此处一般图基数花算法可用 O(n(m+n²)) 作上界，带权匹配核心为 O(n³)。中国邮递员对每个奇度点运行一次 Dijkstra，在奇度点闭包中匹配，最后的遍历时间和扩展后边数成正比。三个 TSP 入口都用 O(n³) 检查三角不等式，Christofides 的带权匹配也至多 O(n³)。[匹配实现](../graphkit/matching.py) · [路线实现](../graphkit/routes.py)

### 网络流与割

`NetworkFlow.ford_fulkerson(source,sink)` 使用 DFS 寻找增广路，`edmonds_karp(source,sink)` 使用 BFS。图必须有向，源汇不同，容量为非负整数或有限有理数。两种算法均支持平行弧、互为反向的原弧、零容量弧及自环。残量网络以原边编号和正反方向定位流量。每条增广路取一次瓶颈值，反向残量边会扣减旧流。

两者返回 `{value,edge_flow,source_side}`。可将 `source_side` 中顶点指向集合外的所有原弧容量求和，结果应等于 `value`。在每个中间顶点，流入量之和等于流出量之和。DFS 版本的时间上界为 O((F+1)(n+m))，对整数容量，F 为最大流值。有理数容量可按分母的最小公倍数缩放后计算该界。BFS 版本的标准增广时间界为 O(nm²)，另有 O(n+m) 初始化。[可执行反向增广样例](../examples/flow-cancellation.json)

### 独立、覆盖与支配

以下方法均属于 [Covering](../graphkit/cover.py)，输入是简单无向图。

| 方法 | 解的类型与检查方式 |
| --- | --- |
| `maximal_matching()` | 边号。任意两条选中边互不相交，所有其余边至少接触一个已匹配顶点。 |
| `minimum_edge_cover()` | 精确最小边覆盖。存在孤立顶点时报错。用最大匹配补齐未匹配顶点，边数为 n−最大匹配大小。 |
| `edge_dominating_set()` | 边号。极大匹配给出 2-近似边支配集，每条边被选中或接触一条选中边。 |
| `vertex_cover()` | 顶点号。极大匹配所有端点的并覆盖每条边，是最小点覆盖的 2-近似。 |
| `independent_set()` | 顶点号。选剩余度数最小的点，删除其闭邻域，直到得到极大独立集。 |
| `dominating_set()` | 顶点号。选剩余度数最大的点，删除其闭邻域。 |
| `set_cover_domination()` | 顶点号。每轮在全部原闭邻域中选择覆盖未支配顶点最多者。每个顶点要么在解中，要么与解中顶点相邻。 |

极大匹配和基于它的覆盖、支配算法为 O(n+m)。最小边覆盖主要开销是一般图最大匹配。剩余度贪心为 O(n²+m)。全候选闭邻域贪心每轮至多扫描 O(n+m) 个邻域元素，总时间 O(n(n+m))。近似比和反例见 [README](../README.md#近似算法怎样验收)。

### 染色与平面

| 方法 | 输入与可验证输出 |
| --- | --- |
| `Coloring.greedy_coloring()` | 简单无向图。返回每个顶点的颜色，从 1 编号。按度降序选择最小可用颜色，最多 Δ+1 色，O(n log(n+1)+m)。 |
| `bipartite_edge_coloring()` | 无向二分图，允许平行边。奇数最大度时去掉饱和所有最大度点的匹配，交替切分剩下的欧拉迹，递归使用相互错开的调色板。按边号返回颜色，非空图恰用 Δ 色。 |
| `misra_gries()` | 简单无向图。扩展邻点互异的扇，交换双色交替路，只旋转所需前缀。每条边返回一种颜色，至多 Δ+1 色。 |
| `Planarity.dmp()` | 简单无向图。按块选择初始圈，逐步将具有共同可行面的片段路径嵌入并分割面，然后在割点拼接各块。不可平面时 `planar=false`，其余字段为 `null`。 |
| `face_coloring()` | 对可平面简单无向图的面作至多四色染色，返回 `{faces,colors}`。使用 DMP 得到嵌入，在对偶图上用饱和度排序及回溯找可行解，最坏为指数时间。 |

DMP 成功时 `rotation[v]` 为 v 周围的循环邻点次序。`faces[f]` 是该面的所有边界游走，每条边界用顶点列表表示，末点隐式接回首点。断开图可能有多条外面边界，面 0 统一表示外面。孤立顶点的平凡边界为 `[v]`。`dual_edges[i]` 给出原边 i 两侧的面编号，桥两侧可为同一面。相异面共边时必须异色。n−m+面数应等于 1+连通分支数。

分治边染色每层进行分区、欧拉划分，并在奇数最大度子问题中调用二分匹配。当前实现为每个子问题分配全图阶数的数组。Misra–Gries 每条边至多进行 O(Δ²+n) 操作。DMP 选择可行面时显式枚举片段、面和固定点。O((n+m)⁴) 是该教学实现的保守时间上界。[染色实现](../graphkit/coloring.py) · [平面性实现](../graphkit/planar.py)
