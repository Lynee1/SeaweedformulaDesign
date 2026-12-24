# seaweedopt — 海藻食品配方设计与优化

[English below](#english)

以海藻及海藻衍生配料（整藻、海藻酸盐、卡拉胶、琼脂）为基础，把食品配方设计表述为约束优化问题。约束包括：

- 色、香、味、形的感官约束（共用感官上限）；
- 响应代理模型（质构、蒸煮损失、接受度）；
- 营养与安全预算（钠、碘、污染物）；
- 六个法域（中国、欧盟、美国、澳新、韩国、日本）的配料许可和法定上限，Codex GSFA 作为参照。

## 安装

```bash
pip install -r requirements.txt      # 或：pip install -e ".[gels,test]"
```

需要 Python ≥ 3.10。

## 快速开始

```bash
python pipelines/run_all.py          # 复现全部结果和图（约 2–3 分钟）
python -m pytest -q tests            # 检查结果与论文数值一致
python examples/sodium_reduction.py --food "poultry sausage" --jurisdiction USA
python examples/older_adults_umami.py --jurisdiction China
```

## 用平台设计一个配方

```python
from seaweedopt import FormulationProblem, load_sensory_cap, add_iodine_budget, apply_legal_caps

p = FormulationProblem('鲜味米粥凝胶')
p.add_variable('nori', 0, None).cap('nori', load_sensory_cap()['cap'], '共用感官上限')   # 干紫菜，% 成品
p.add_variable('kombu_dashi', 0, 100)                                                   # 海带高汤，% 成品
add_iodine_budget(p, {'nori': 14, 'kombu_dashi': 110}, 'China')                         # 每份 ≤ UL/3
p.maximise({'nori': 25.5, 'kombu_dashi': 0.25})                                         # 游离谷氨酸，mg/100 g
print(p.solve())    # 最优解、目标值，以及起约束作用的条件（含来源）
```

`apply_legal_caps(p, food, {变量: 胶体名}, 法域)` 会把法规普查得到的法定上限设为变量上界；未获许可的胶体上界为 0。

## 目录

| 路径 | 内容 |
|---|---|
| `seaweedopt/` | 核心库：`optimizer`（线性规划建模与求解，报告起约束作用的条件）、`surrogate`（过原点线性代理模型与整项研究重抽样）、`constraints`（感官上限、法定上限、碘预算） |
| `pipelines/` | 按编号顺序复现论文结果：10–12 感官，20–21 法规普查与 Codex，30–34 设计任务（老年人、减钠、成本、分子料理凝胶），40 回放，50–52 图 |
| `examples/` | 平台用法示例 |
| `tests/` | 与论文数值的一致性检查 |
| `data/` | 数据库（SQLite，只读）和输入表，说明见 `data/README.md` |

## 局限

- 代理模型是线性的，只在数据范围内使用。跨研究预测新食品的感官评分不可靠，推荐配方是试验的起点，不是预测。
- 补充图 2（设计空间）由旧版语料生成，本仓库没有复现。
- 原始的 FAO 和 UN Comtrade 下载文件没有随仓库分发，获取方法见 `data/raw/README.md`。

## 引用与许可

论文发表后补充引用信息。许可证尚未确定，见 `LICENSE`。

---

<a id="english"></a>
# seaweedopt — formulation design for seaweed foods

seaweedopt formulates seaweed food design as a constrained optimisation problem. The constraints are:

- sensory limits for colour, aroma, taste and texture (the shared sensory limit);
- linear response surrogates (texture, cooking loss, acceptability);
- nutrient and safety budgets (sodium, iodine, contaminants);
- ingredient permissions and legal maxima in six jurisdictions (China, EU, USA, ANZ, Korea and Japan), with Codex GSFA as a reference.

**Install.** Run `pip install -r requirements.txt`. Python 3.10 or later is required.

**Reproduce.**
- `python pipelines/run_all.py` regenerates all results in `results/` and all figures in `figures/`.
- `python -m pytest -q tests` checks the results against the published values.

**Use.** Build a `FormulationProblem` with these steps:
1. Add the variables and their bounds.
2. Tighten bounds with `cap()` for the sensory limit, or with `apply_legal_caps()` for legal maxima.
3. Add linear responses with lower or upper limits, for example `add_iodine_budget()`.
4. Set the objective with `minimise()` or `maximise()`.
5. Call `solve()`. It returns the optimum and the constraints that bind it, each with its source.

See `examples/` for worked cases.

**Limits.**
- The surrogates are linear and are used only within the range of their data.
- Recommended formulations are starting points for experiments, not predictions of sensory scores for new foods.
