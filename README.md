# PixelScene · v0.2.0

写一份可编辑的三维场景，输出原生像素画、可复用的透明部件和能原位合成的可见层。相机、光照与像素绘制各自可控。

![海港邮局，左为日间，右为黄昏。两幅共用同一份几何。](docs/pair.png)

[海港邮局 2×](docs/harbor.png) · [从零搭一个场景](docs/authoring.md) · [Codex Skill](.agents/skills/pixelscene/SKILL.md) · [实测数据](docs/report.json)

## 跑一次

推荐 Python 3.12，在仓库根目录的虚拟环境中运行。仅依赖 NumPy 和 Pillow，计算在本地 CPU 完成。

```sh
python -m pip install -r requirements.txt
python -m pixelscene demo
```

先看 `build/ink/frame.png` 和 `build/review/remove.png`。控制台会打印核验结果，完整记录在 `build/report.json`。反复运行会更新同名文件，可用 `demo -o build/second` 另存。

| 要做的事 | 对应文件 |
| --- | --- |
| 调整相机、部件、材质 | [海港配方](examples/harbor.py) 和 [邮车](examples/cart.py) |
| 改变太阳或局部灯 | [日光](examples/day.json) 和 [黄昏](examples/dusk.json) |
| 取出可复用的完整部件 | `build/ink/parts/`，每件独立投影、单独求光、裁去透明边 |
| 原位置合成 | `build/ink/layers/`，每层只含这一帧中最前面的像素 |
| 读取锚点与遮挡关系 | `build/ink/manifest.json`，完整件粘贴左上角等于 `target - anchor` |

## 一条命令检查拆件

```sh
python -m pixelscene compare examples/mill.py examples/mill.json --omit sails -s light -o build/mill
```

![金穗磨坊、拆除风帆和变化分区](docs/mill.png)

看 `build/mill/changes.png`。**青色**是露出的建筑，**紫色**是恢复透明的背景，**橙色**是原本可见且直射光增加的表面。前后两套完整输出分别在 `before/`、`after/`。数量、接收部件和阈值见 `report.json`。

| 场景与移除件 | 露出部件 | 恢复透明 | 共同表面 | 直射增加 |
| --- | ---: | ---: | ---: | ---: |
| [海港邮局](examples/harbor.py) · 邮车 | 2,326 | 0 | 89,834 | 647 |
| [露台](examples/terrace.py) · 柠檬树 | 1,530 | 0 | 11,662 | 1,148 |
| [金穗磨坊](examples/mill.py) · 整组风帆 | 5,762 | 7,593 | 43,901 | 3,415 |

单位均为像素。直射增加统计所有保留部件，要求朝光余弦大于 0.1。共同表面按部件 ID、件内三角面与深度匹配。移走排在雏菊前面的柠檬树，雏菊仍有 750 个像素被正确认出。[更多命令与统计口径](docs/authoring.md#在另一套场景上试验遮挡)

## 移走邮车会怎样

![左上为原图，右上为隐藏可见层后的缺口，左下为重新投影和求光的结果，右下标记原阴影减弱区域。](docs/remove.png)

这张 384×240 的图有 15 个部件。从磁盘读回可见层，合成与原图相差 **0 像素**。只关掉邮车图层会留下 2,326 个空位。用 `--omit cart` 重新投影和求光，补回 1,619 个码头像素和 707 个台阶像素。

右下橙色标记另有 **647 个像素**在移车后获得更多直射光。这张演示图只检查码头和台阶上朝光余弦大于 0.1 的共同表面，排除了刚露出的区域。新图在 `build/clear/frame.png`。

![台阶、主体和窗口的独立完整件与整景可见层，同一位置对照](docs/parts.png)

完整件保留当前视角下被其他物体挡住的结构。可见层保留彼此的遮挡、投影与接触影。交叠由逐像素深度决定，清单中的声明顺序只解决等深情况。改布局后，从三维配方重建整景。

## 分步运行

```sh
python -m pixelscene project examples/harbor.py -o build/geo.npz
python -m pixelscene light build/geo.npz examples/day.json --maps build/sun -o build/day.npz
python -m pixelscene render build/geo.npz build/day.npz -s ink -o build/ink
python -m pixelscene compose build/ink -o build/rebuilt.png
```

- **换光**时保留 `geo.npz`，用另一份灯光 JSON 执行 `light` 和 `render`。在绘制前就能查看 `build/sun/` 中的入射、主光可见度、环境遮蔽、局部光和合计受光。
- **换风格**时只运行 `render`，保留两个 NPZ。下图从左到右依次为 `ink` 选择性描边、`cluster` 硬边限色和 `light` 冷暖分色。风格名 `light` 仅选择画法，光源由独立的 `light` 命令计算。
- **改结构**时重新执行前三步。比如在 `project` 加 `--omit cart`，后续使用新输出路径。光照文件记录了几何摘要，混用旧光照会报错。

![同一组日光数据，三种像素画法](docs/styles.png)

每份 `manifest.json` 的 `render` 字段都记录画法、相机、移除项以及几何、光照、预设和画面摘要。[如何核对输入](docs/authoring.md#追溯一次导出)

## 交给 Codex

仓库自带 [pixelscene Skill](.agents/skills/pixelscene/SKILL.md)，在此项目中可以直接提出这样的需求。

> 用 $pixelscene 做一处 160×104 的黄昏露台，后墙有亮窗，前景有两盆高矮不同的植物。给出独立部件，再移走高的一盆，检查露出的窗户和地上的投影。

![原露台](docs/terrace.png)　![移走柠檬树后](docs/terrace-clear.png)　[配方和命令](docs/authoring.md#在另一套场景上试验遮挡)

## 验证范围

```sh
python -m unittest discover -s tests -v
```

三场景回归以 [首版冻结数据](tests/frozen.json) 为准，核对 218 张输出图的解码像素和 6 份清单的原有字段。新加的导出信息另外校验。画面或清单不符合基准，测试会以非零状态退出。

当前面向静态、正交、不透明的场景。阴影采用深度图，环境遮蔽用可见邻点近似，细杆和薄边可能受采样影响。视窗与锚点可调整，示例没有实测游戏引擎碰撞、寻路或运行时遮挡。

示例均由本仓配方生成。仓库未附游戏素材、外部贴图或第三方源码。公开分发前仍需由权利人确定代码与示例素材的许可。
