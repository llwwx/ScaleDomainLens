<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ScaleDomainLens · 误差区间能完整显示吗？" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ScaleDomainLens/actions/workflows/ci.yml)

</div>

**出图前检查数据点与误差界是否超出比例尺定义域或坐标轴范围，并查看建议的轴限。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

对数轴上限为 100，中心值 10 在视窗内，但误差上界 120 会被截断。建议保留原下限 0.1，只扩展上限。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python scaledomainlens.py examples/limits.json --json
```

[输入](examples/limits.json) → [完整报告](examples/limits.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"series":1,"points":2,"visible":1,"violations":1,"blocked_axes":0}
```

</details>

<img src="assets/concept.zh-CN.svg" alt="中心值 10 在视野内，误差上界却达到 120。把对数轴上限从 100 扩到 120 可保留下限 0.1。" width="100%">

> 先看完整误差范围，再确认图表。建议值只给出放宽后的视口边界，原始数据保持不变。

## 什么时候适合调整坐标范围？

设置 `suggest_limits: true` 后查看 `details.axis_advice.y`。所有中心点与误差界限的观测范围为 `[0.5,120]`，建议范围为 `[0.1,120]`。原范围不会缩小。未指定原范围时，建议直接使用全部观测范围，不额外留白。

若区间无效、对数轴出现非正值或常量数据没有有效跨度，该轴建议返回 `null`，原因见 `blockers`。原有可见性判定保持不变。工具只读取数值，不渲染或修改图表。

## 为什么用 ScaleDomainLens

- 对数轴出现零。
- 误差线越过定义域。
- 坐标范围裁掉数据点。

## 工作原理

逐点检查坐标、可选误差区间与线性或对数轴范围。分别记录非正值、无效区间和被视窗裁剪的点，再统计每个序列中仍可见的点数。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python scaledomainlens.py examples/clean.json
python -m pip install .
scaledomainlens examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
scaledomainlens examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="ScaleDomainLens 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from scaledomainlens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["series"][0]["points"][1]["y"] = 0
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "series": 1,
  "points": 2,
  "visible": 1,
  "violations": 2
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
scaledomainlens examples/clean.json --json > report.json
```

## 输入与输出

`axes` 为 `x`、`y` 分别指定 `scale`（`linear` 或 `log`）及可选的递增范围 `limits`。`series` 的每项包含 `id` 和 `points`。每个点都需 `x` 和 `y`。误差界限 `x_low`、`x_high` 或 `y_low`、`y_high` 必须成对提供，且区间应包含对应坐标。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `axes` | 对象 (2) | 对象 (2) |
| `series` | 数组 (1) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `series` | `1` | `1` |
| `points` | `2` | `2` |
| `visible` | `2` | `0` |
| `violations` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
scaledomainlens [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

线性轴允许负值。对数轴要求坐标和误差界限都严格为正。检查只处理数值，不读取或渲染图像文件。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
