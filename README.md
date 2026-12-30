<a href="examples/dijkstra.json">
  <picture>
    <source media="(max-width: 600px)" srcset=".github/dijkstra-mobile.svg">
    <img width="100%" src=".github/overview.svg" alt="GraphKit 有向图示例。实线为最短路 0 → 2 → 1 → 3，边权依次为 2、1、3。虚线为另外两条边，顶点 4 孤立。">
  </picture>
</a>

**GraphKit** 提供从最短路到平面嵌入的 63 个图算法接口。学习图论时，可以用 Python 逐条核对最短路经过的边。批量验收时，可以用 JSON 传入图和参数，从命令行读取前驱数组、匹配或割集。

**[算法索引](docs/algorithms.md)** · [Python 示例](#用-python-还原最短路) · [9 份输入样例](examples/) · [预期输出](examples/expected.json) · [离线验收](#从零验收)

图中从 0 到 3 有三条路。只走两条边，经过 1 的代价是 `7 + 3 = 10`，经过 2 则是 `2 + 9 = 11`。多走一条边，沿实线走 **0 → 2 → 1 → 3**，代价降到 **2 + 1 + 3 = 6**。点击上图可查看 [Dijkstra 的原始输入](examples/dijkstra.json)。

## 用 Python 还原最短路

准备 Git 和带有 `venv`、`ensurepip` 的 Python 3.10 或更高版本。Linux/macOS 若只提供 `python3`，将下面的 `python` 换成 `python3`。

```sh
git clone https://github.com/teng78/oop-graph-algorithms.git
cd oop-graph-algorithms
python scripts/run.py run examples/dijkstra.json
```

最后一条命令会自动准备离线环境并打印[完整 JSON 结果](#助教或-agent-如何添加用例)。在仓库根目录启动 `.venv/bin/python`（Windows 用 `.\.venv\Scripts\python.exe`），粘贴下面的代码，直接从结果对象取出一条路径。

```python
from graphkit import DiGraph, ShortestPaths

edges = [(0, 1, 7), (0, 2, 2), (2, 1, 1), (1, 3, 3), (2, 3, 9)]
paths = ShortestPaths(DiGraph(5, edges)).dijkstra(source=0)
route = paths.path_to(3)
print(route.vertices, route.edges, route.cost)
print(paths.path_to(4))
```

```text
[0, 2, 1, 3] [1, 2, 3] 6
None
```

第一行依次是顶点、边编号和总权重。边从 0 开始编号，因此 `edges[1]` 是第一段 `0 → 2`。孤立顶点 4 没有路径，[`path_to(4)`](graphkit/paths.py#L16-L27) 返回 `None`，JSON 中的 `distance[4]` 则是 `null`。

**试改一条边。** 将最后的 `(2, 3, 9)` 改为 `(2, 3, 3)`，重新运行代码。现在走 **0 → 2 → 3** 只要 5，边编号变为 `[1, 4]`。[Dijkstra](graphkit/paths.py#L67-L79) 要求所有边权非负，含负权边时可查看 [Bellman–Ford 的适用条件](docs/algorithms.md#路径与生成树)。

## 从零验收

克隆后，在仓库根目录执行以下命令即可验收。可以跳过上面的示例。

```sh
python scripts/run.py check
```

首次运行 `scripts/run.py` 时，脚本会在仓库内创建 `.venv`，用固定 SHA-256 校验并离线安装随仓库附带的 NetworkX wheel。后续运行复用该环境。`check` 依次执行 28 项单元及性质测试与 9 个独立 CLI 样例。成功时单元测试显示 `OK`，末行是 `9 CLI cases passed`，进程退出码为 `0`。任何测试失败都会返回非零退出码。克隆完成后，整个验收过程均可断网运行。

### 常用命令

| 目的 | 在仓库根目录执行 |
| --- | --- |
| 仅准备虚拟环境 | `python scripts/run.py setup` |
| 输出全部算法名、Python 类名和必需参数（JSON） | `python scripts/run.py list` |
| 运行自带的 Dijkstra 输入 | `python scripts/run.py run examples/dijkstra.json` |
| 运行助教自己的输入 | `python scripts/run.py run /path/to/case.json` |
| 从标准输入读取 | `python scripts/run.py run -` |
| 只跑 9 个示例并和预期输出逐项比较 | `python scripts/run.py cases` |
| 只跑单元测试 | `python scripts/run.py test` |
| 只跑一个测试类 | `python scripts/run.py test tests.test_paths_flow.FlowTests` |
| 跑一条勘误回归 | `python scripts/run.py test tests.test_structure.GraphTests.test_root_blocks_and_parallel_edges` |

Linux/macOS 也可以运行 `sh scripts/run.sh check`。Windows PowerShell 可以运行 `.\scripts\run.ps1 check`。两者将参数和退出码传给同一个 Python 脚本。路径包含空格时请加引号。如果 Linux 创建环境时报缺少 `ensurepip`，请通过系统包管理器安装与解释器版本配套的 `python3-venv`，再执行 `check`。

## 助教或 agent 如何添加用例

将下面的输入保存为 UTF-8 编码的 `case.json`。边按输入顺序编号。即使权重相同，两条平行边也拥有独立的编号。

```json
{
  "algorithm": "dijkstra",
  "graph": {
    "n": 5,
    "directed": true,
    "edges": [[0, 1, 7], [0, 2, 2], [2, 1, 1], [1, 3, 3], [2, 3, 9]]
  },
  "params": {"source": 0}
}
```

执行 `python scripts/run.py run case.json`，标准输出是一个 JSON 对象。

```json
{"algorithm":"dijkstra","result":{"distance":[0,3,2,6,null],"parent":[null,2,0,1,null],"parent_edge":[null,2,1,3,null]}}
```

从终点 3 反查 `parent`，依次读到 1、2、0。对同一串顶点 3、1、2 查询 `parent_edge`，得到 3、2、1。把这个顺序反过来，就是 Python 返回的边编号 `[1, 2, 3]`。

如果要用管道输入，POSIX shell 可以运行 `python3 scripts/run.py run - < examples/dijkstra.json`，PowerShell 可以运行 `Get-Content -Raw examples/dijkstra.json | python scripts/run.py run -`。

| 字段 | 约定 |
| --- | --- |
| `algorithm` | `list` 所列的精确方法名，如 `hopcroft_karp`、`christofides`、`dmp`。 |
| `graph.n` | 非负整数，顶点编号为 `0` 到 `n-1`。可以单独表示孤立顶点。 |
| `graph.directed` | 可省略，默认为 `false`。有向边 `[u,v]` 从 `u` 指向 `v`。 |
| `graph.edges` | 可省略，默认为空数组。每条边写作 `[u,v]` 或 `[u,v,w]`。默认权为 1，最大流将权解释为容量。 |
| `params` | 无参数时可省略。有参数时，键名见 `list`。图并、交、联和同构等二元运算用 `other` 传入同结构图对象。 |
| 数值 | 输入用 JSON 数字，允许有限小数。内部按十进制字面值转精确有理数。整数结果输出 JSON 整数，非整数结果输出约分后的 `"分子/分母"` 字符串，如 `"3/10"`。 |
| 成功 | 退出码 `0`，stdout 为 `{"algorithm":...,"result":...}`。无完美匹配、非二分图等正常否定答案见算法索引。 |
| 错误 | 文件、JSON、参数或算法前提错误时，`run` 返回 `2`，stderr 为 `{"error":"..."}`。缺失的顶点、负圈、不满足三角不等式都有相应诊断。 |

可把单次执行放进评分循环。预先运行 `setup` 后可直接调用虚拟环境的 Python，跳过脚本启动时的环境检查。以下是 POSIX 示例。

```sh
.venv/bin/python -m graphkit list
.venv/bin/python -m graphkit run examples/flow-cancellation.json
```

Windows 对应解释器为 `.venv\Scripts\python.exe`。多解问题可检查证书，例如匹配的边无公共端点且数量正确，欧拉迹的边编号恰好覆盖输入边一次。仓库中固定用例的输出在 [examples/expected.json](examples/expected.json)，新增演示可以在 `examples/` 写输入并在该清单追加预期值。

## 课程覆盖

本库按程龚《图论与算法》第 1–10 章组织，另收录配套课件的单源与多源最短路、竞赛图构造。[算法索引](docs/algorithms.md)列出了教材编号、输入条件、返回格式和复杂度。

| 教材章节 | 主要内容 |
| --- | --- |
| 1 图的基本概念 | 邻接/关联矩阵、诱导子图、删边、补图、交、并、不交并、联和同构映射。 |
| 2 连通和遍历 | DFS、BFS、连通分支、割点、桥、距离、半径、直径、中心。 |
| 3 圈和遍历 | 树和二分图判定，Fleury、Hierholzer 欧拉迹，哈密尔顿路与圈搜索。 |
| 4 连通度 | 双连通块的边集、孤立点，基于单位流及点拆分的边/点连通度。 |
| 5 匹配 | 匈牙利增广路、Hopcroft–Karp 分层增广、一般图 Edmonds 花算法、完美匹配、最小权完美匹配。 |
| 6 赋权图 | Dijkstra、Prim、Kruskal、中国邮递员、最近邻 TSP、Christofides–Serdyukov 和双树近似。 |
| 7 有向图 | 强连通定向、Tarjan SCC、缩图、拓扑排序、有向距离、Ford–Fulkerson 和 Edmonds–Karp。 |
| 8 独立、覆盖和支配 | 极大匹配、最小边覆盖、近似边支配、点独立、点覆盖、点支配。 |
| 9 染色 | 二分图 Δ 边染色的分治算法（含最大度点匹配与欧拉划分）、Misra–Gries 扇旋转、按度降序的贪心点染色。 |
| 10 平面 | DMP 判定、块嵌入拼接、各点旋转顺序、面边界、对偶图和面染色。 |
| 配套课件补充 | Bellman–Ford、DAG 最短路、差分约束、逐边扩展与重复平方 APSP、Floyd–Warshall、Johnson、传递闭包、竞赛图哈密尔顿路与王。 |

范围依据是教材正文算法和可见配套课件的讲解内容。课件末尾按学号分组的开放调研题可自行选算法，未计入上述覆盖数。算法编号对应关系见[逐章索引](docs/algorithms.md#教材算法号与实现)。

## 面向对象设计与 Python 调用

`Graph` 保存无向边，`DiGraph` 继承相同的存储和校验接口，并按弧的方向生成邻接表。`Edge` 是冻结的数据类。`ShortestPaths`、`Matching`、`Routes` 等求解器通过构造函数接收图。一次调用的访问标记、残量或染色状态都保存在调用内部，同一图可以反复用于不同算法。`Walk`、`Distances`、`SearchTree` 和 `Flow` 等结果对象保留复核所需的信息。

除了上面的最短路，还可以在同一虚拟环境中检查匹配的大小，以及邮递员路线是否覆盖全部边。

```python
from graphkit import Graph, Matching, Routes

flower = Graph(6, [(0, 1), (1, 2), (2, 0), (0, 3), (1, 4), (2, 5)])
assert len(Matching(flower).blossom()) == 3

streets = Graph(4, [(0, 1, 2), (1, 2, 1), (2, 0, 2), (1, 3, 3)])
tour = Routes(streets).chinese_postman()
assert tour.cost == 11
assert set(tour.edges) == set(range(len(streets.edges)))
```

需要在别的 Python 项目使用本库时，可在目标虚拟环境内执行 `python -m pip install .`。常规 pip 安装可能访问包索引。仓库内的离线验收使用前述 `scripts/run.py` 即可。

## 近似算法怎样验收

记最优目标值为 OPT，输出目标值为 ALG，Δ 为最大度。旅行商的三个入口均检查无向、简单、完备、非负权和三角不等式。无权覆盖、独立、支配问题采用简单无向图。边权在这些无权问题中不参与目标函数。

| 接口 | 可复核的性质或界 |
| --- | --- |
| `nearest_neighbor` | 从 0 出发，每步走向最近的未访问点。度量 TSP 上 ALG ≤ (⌈log₂ n⌉+1)·OPT/2（n ≥ 2）。 |
| `double_tree` | 将 MST 的边加倍，求欧拉回路并略过重复点，ALG ≤ 2·OPT。 |
| `christofides` | 对 MST 奇度点求最小权完美匹配，再拼欧拉回路并取捷径，ALG ≤ 3·OPT/2。 |
| `vertex_cover` | 取极大匹配每条边的两个端点，ALG ≤ 2·OPT。 |
| `edge_dominating_set` | 极大匹配同时支配所有边，边数 ≤ 2·OPT。 |
| `independent_set` | 每轮选剩余图中的最小度点并移除闭邻域，得到极大独立集。可用保守界 OPT ≤ (Δ+1)·ALG。 |
| `dominating_set` | 按教材 8.5 在剩余顶点中选择最大度点，结果支配全图。测试覆盖了该选择规则与集合覆盖贪心产生不同解的情形。 |
| `set_cover_domination` | 在全部原顶点中反复选择能覆盖最多未覆盖顶点的闭邻域，ALG ≤ H(Δ+1)·OPT，其中 H(k)=1+1/2+…+1/k。 |
| `greedy_coloring` / `misra_gries` | 分别验证相邻顶点或相邻边异色，颜色数均 ≤ Δ+1。二分图专用边染色达到最优值 Δ。 |

教材 8.5 的候选点会随其闭邻域一起被删除。一个中心连 12 个枢纽，每个枢纽又连 10 个私有叶子时，最优解取 12 个枢纽。教材规则先取中心，随后选入所有 120 个叶子，共 121 点。集合覆盖版本仍可选择已被支配的枢纽，返回 13 点。这个用例解释了上表为何只对 `set_cover_domination` 标注调和数界。

## 实现、勘误与测试

| 路径 | 阅读或验收用途 |
| --- | --- |
| [graphkit/](graphkit/) | 图模型、算法类和结果类型。`cli.py` 给出完整接口注册表。 |
| [docs/algorithms.md](docs/algorithms.md) | 教材编号和源码的对应关系、参数、返回值、边界及实现复杂度。 |
| [examples/](examples/) | 9 份可直接送入 CLI 的输入和对应预期输出，包括一个预期失败的负圈用例。 |
| [scripts/](scripts/) | 跨平台入口、PowerShell/shell 包装和逐例比对脚本。 |
| [tests/](tests/) | 精确小图对照、性质测试、命令行协议及勘误回归。随机测试使用固定种子。 |
| [vendor/](vendor/) | 离线依赖及来源。库中只有最小权完美匹配调用 NetworkX 带权花算法。一般图最大基数匹配、DMP 和边染色均有本库实现。 |
| [.github/workflows/test.yml](.github/workflows/test.yml) | 在 Linux 和 Windows 上通过同一条 `check` 命令执行验收。 |

测试逐项检查最大流的容量、流量守恒和最小割，对小图穷举割、生成树、匹配、覆盖或旅行商最优解，并用独立实现核对平面性。对所有至多七阶的 1,253 个非同构简单图，验证 DMP 判定、平面嵌入的欧拉公式、面边界的双向边计数和染色约束。

与勘误表有关的三条回归可单独运行。`test_root_blocks_and_parallel_edges` 覆盖 DFS 根为割点时输出全部块。`flow-cancellation.json` 覆盖撤销旧流后继续增广。`vertex-cover.json` 覆盖匹配包含多条边时累积所有端点。扇旋转实现记录不同邻点，只旋转选定前缀，对应第 141 页说明。

课程参考为程龚编著《图论与算法》（清华大学出版社）、该书第 1 版勘误表，以及配套图论课件。仓库中的代码和测试可以独立运行。
