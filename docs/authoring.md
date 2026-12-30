# 写一个自己的场景

仓库示例美术临摹自《人格解体》，仅供非商业研究。商用时请剔除相关内容，使用自己的设计或已获商用授权的素材。[使用条款](../LICENSE.md)

从仓库根运行。把下面配方存为 `pier.py`，再将灯光存为 `sun.json`。配方是可执行的 Python，只运行可信来源。

```python
from pixelscene import Scene

def build():
    s = Scene((144, 96), base=92, elevation=35)
    s.material("rock", "a99e97", "brick")
    s.material("blue", "23747c")
    s.material("rim", "f1c777")
    deck = s.part("deck", (72, 12, 0), "pier")
    deck.box("rock", (-64, 0, -7), (64, 106, 0))
    post = s.part("post", (60, 35, 0), "pier")
    post.beam("blue", (0, 0, 0), (0, 0, 46), 7, 5)
    post.box("rim", (-8, -8, 44), (8, 8, 48))
    return s
```

```json
{
  "sun": [-0.8, -0.4, 1],
  "ambient": [0.42, 0.5, 0.64],
  "direct": [0.9, 0.8, 0.62],
  "warm": [1, 0.6, 0.25],
  "lamps": [{"part": "post", "offset": [0, -12, 36], "radius": 62, "power": 2}]
}
```

```sh
python -m pixelscene project pier.py -o build/pier.npz
python -m pixelscene light build/pier.npz sun.json --maps build/pier-light -o build/sun.npz
python -m pixelscene render build/pier.npz build/sun.npz -s ink -o build/pier
python -m pixelscene compose build/pier -o build/rebuilt.png
```

改动灯光时，重新执行 `light` 和 `render`。只想换画法，执行 `render` 就够了。用 `-s ink` 加深轮廓，`-s cluster` 减少颜色，`-s light` 加强冷暖对比。

![海港邮局的三种画法](styles.png)

## 在另一套场景上试验遮挡

![露台与柠檬树](terrace.png)　![移开柠檬树](terrace-clear.png)

这套 [160×104 露台](../examples/terrace.py) 从文字需求按仓库 Skill 搭建，包含两盆植物、墙、窗和地面。以下命令保留原画与移树版本。比较两版的 `maps/local.png`，查看窗光是否照到原来被树挡住的地砖。

```sh
python -m pixelscene compare examples/terrace.py examples/terrace.json --omit lemon -o build/terrace
python -m pixelscene compare examples/harbor.py examples/day.json --omit cart -o build/harbor
python -m pixelscene compare examples/mill.py examples/mill.json --omit sails -s light -o build/mill
```

`compare` 只执行一次配方，依次为两种布局计算投影、光照和像素画。可重复指定 `--omit` 一次移除多个部件。每种组合使用不同的输出目录。打开 `before/frame.png`、`after/frame.png` 和 `changes.png` 对照 `report.json`。

| 读数 | 统计位置 |
| --- | --- |
| `removed_pixels` | 被移除件原来的可见像素总数 |
| `revealed_pixels`、`transparent_pixels` | 上述区域中分别露出保留件和透明背景的像素。两数之和等于移除量，`revealed` 逐件列出补回量 |
| `common_pixels`、`common_by_part` | 两次都命中同一表面的位置，总计及逐件计数 |
| `direct.eligible` | 共同表面中属于 `receivers` 且朝光余弦严格大于 `cosine_gt` 的位置 |
| `direct.increased`、`direct.increased_and_repainted` | 其中主光可见度升高的位置，以及同时改变了最终颜色的位置 |
| `direct.zero_to_one` | 其中从全遮光变成完全通光的位置 |

默认检查所有保留件，阈值 0.1。给露台命令追加 `--receiver terrace`，此时只统计露台部件，直射增加从 1,148 变成 646。这个部件包含地砖、底座和栏杆，646 个像素里有 644 个是地砖，2 个是栏杆。可重复指定接收件。给磨坊命令追加 `--min-cosine 0` 可计入掠射表面，直射增加从 3,415 变成 3,534。调整这两个选项不会改变补全量。局部灯与环境遮蔽不计入直射。

非末位部件移除后，全局面编号会改变。程序先按部件 ID 核对原点、三角面坐标、件内顺序与材质，再把新编号映回原编号，要求命中深度相同。相机、灯光预设、画法或保留几何不一致时停止比较。补回量、透明量或受光变化为零都可能合理，是否符合设计由具体场景的测试判断。

要在现有 v0.2 导出上改统计范围，无需重渲染。在仓库根目录运行下列 Python 代码。

```python
from pathlib import Path
from pixelscene.compare import compare

def inputs(folder):
    root = Path("build/terrace") / folder
    return root / "geo.npz", root / "light.npz", root

report, removed_mask, brighter_mask = compare(
    inputs("before"), inputs("after"), receivers=["terrace"]
)
print(report["direct"])
```

## 空间和组合

X 向右，Y 远离镜头，Z 向上。相机正交，俯角用度数。屏幕左上为原点，屏幕 X 等于 `offset + scale * x`，屏幕 Y 等于 `base - scale * (y * sin(a) + z * cos(a))`。默认 `scale=1`、`offset=0`。每个像素取中心样本。缩小前检查细杆会否完全落在两个样本之间。

`s.part(id, origin=(0,0,0), group="scene")` 建立独立部件。id 以小写英文字母开头，可含小写字母、数字、下划线和短横线。几何坐标都相对 origin。移动时只改 origin，附属灯会一起移动。group 是组合标签，没有父子变换。按深度逐像素比较，等深时后声明的面或部件优先。

| 方法 | 几何约定 |
| --- | --- |
| `p.box(mat, low, high)` | 三维对角点，每个轴的下限小于上限 |
| `p.prism(mat, points, delta)` | 顺着边界排列的共面凸多边形，沿三维向量挤出 |
| `p.beam(mat, start, end, radius, end_radius=None, sides=8)` | 两端点之间的圆柱或截锥 |
| `p.oval(mat, center, radii, sides=8, rings=4)` | 用三轴半径定形的低多边形椭球 |

`s.material(name, color, pattern="plain", emission=0)` 使用六位 RGB 色值，纹理可选 `plain / wood / brick / plaster / tile / glass / water`。纹理随局部表面移动。`emission` 在 0 到 1 之间调节自亮，1 保留材质自身颜色，向邻面投光需另设灯。所有表面不透明，包括玻璃纹理。

## 重算边界

| 改动 | 从哪一步开始 | 复用什么 |
| --- | --- | --- |
| 形体、部件位置、相机、配方内的材质定义 | `project` → `light` → `render` | 配方与合适的灯光预设 |
| 光源方向、颜色、强度、位置或半径 | `light` → `render` | 原几何文件 |
| 像素风格、纹理算法、描边 | `render` | 同一对几何与光照文件 |
| 原位可见层重组 | `compose` | 清单和可见 PNG |

几何文件内含材质，因此改配方中的色值也会改变缓存。渲染会验证光照文件记录的几何 SHA-256。它不检查后来改动的源配方或灯光 JSON。改源文件后按表更新。不同组合请使用各自的输出目录，同名结果会被覆盖。

`sun` 指向太阳。环境色、直射色和局部灯色均为三通道系数。每个局部灯引用所属部件及局部偏移，设正半径和非负强度。出光点宜放在不透明灯罩外。方向光使用覆盖场景的双倍采样密度深度图，结合四个邻近测试。局部灯检查到表面的线段是否穿过三角形。环境遮蔽根据可见邻点近似，视角变动时接触影可能改变。这是一套可控的美术光照。

## 追溯一次导出

`manifest.json` 的 `render` 保存 `style`、`camera` 和 `omitted`。其余字段都是 SHA-256 十六进制摘要。

- `geometry_sha256` 和 `lighting_sha256` 分别对应传给 `render` 的两个 NPZ 文件的原始字节。
- `rig_sha256` 对应光照缓存内的预设。用 Python 解析 JSON 后按 `json.dumps(rig, sort_keys=True, separators=(",", ":")).encode()` 计算输入，空格或键顺序不影响结果。
- `rgba_sha256` 对应 `frame.png` 解码后的逐行 RGBA 字节。改 PNG 压缩级别不会改变这个摘要。

摘要用于核对输入，复跑仍需保留配方和灯光 JSON。旧清单仍支持 `compose`。要将首版结果用于新版比较，可从原来的几何与光照 NPZ 重新 `render` 到新目录，生成带摘要的清单。

## 输出约定

- `frame.png` 是原生 RGBA。每次导出均回读并核对所有 `layers/` 图层合成的结果。每一格只归最前面的部件，透明处 RGB 清零。完全被遮挡的部件可见层为空。
- `parts/` 保留单件独立投影、自身遮挡、环境和太阳以及自身附属灯。每件按非透明区域裁紧，允许超出相机画框。完整件是固定视角下的独立图像，旋转视角仍需三维配方。
- `manifest.json` 记录声明顺序 order、组名 group、世界原点 origin、屏幕目标 target、图内锚点 anchor 与相对文件路径。锚点可在裁图外。像素核算遵循 `complete_pixels = visible_pixels + offscreen_pixels + sum(occluded_by.values())`。occluded_by 记录各处最终胜出的前景，不能据此推断所有部件存在统一前后顺序。要量测移除后实际补回的区域，将移除件原可见遮罩和新画面的每层分别取交集。
- `maps/` 提供主光可见度 visibility、入射余弦 cosine、环境可见度 ao、局部光 local、合计 RGB 光照 energy。预览把 0…1 映射到 0…255，超出部分截断。光照 NPZ 保存浮点值，可用 `numpy.load(..., allow_pickle=False)` 检查。
- 只隐藏可见层会留下透明洞。完整件直接覆盖也会丢掉跨件阴影。移除部件用 `project --omit post`，可重复指定，再换新文件运行后两步。

## 示例测试

```sh
python -m unittest discover -s tests -v
```

测试会核对三个场景的 218 张图和 6 份部件清单。下表按像素计数，检查所有保留部件，朝光余弦大于 0.1。

| 移除的物件 | 露出后方部件 | 恢复透明 | 两次都可见的同一表面 | 直射光增加 |
| --- | ---: | ---: | ---: | ---: |
| 海港邮局的邮车 | 2,326 | 0 | 89,834 | 647 |
| 露台的柠檬树 | 1,530 | 0 | 11,662 | 1,148 |
| 金穗磨坊的风帆 | 5,762 | 7,593 | 43,901 | 3,415 |

[海港邮局的完整测试记录](report.json) · [测试代码](../tests/)
