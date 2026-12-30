# PixelScene

用 Python 搭一个三维场景，把它画成像素图。房子、树和道具都能单独导出成透明 PNG。

![海港邮局的白天和黄昏](docs/pair.png)

同一间邮局，左边是白天，右边是黄昏。换一份灯光配置就能得到这两张图。

## 先跑个例子

下载仓库，在项目目录里运行下面两条命令。推荐 Python 3.12，只需要 NumPy 和 Pillow。

```sh
python -m pip install -r requirements.txt
python -m pixelscene demo
```

打开 `build/ink/frame.png` 看原图。想改场景，可以从 [海港邮局](examples/harbor.py)、[露台](examples/terrace.py) 或 [金穗磨坊](examples/mill.py) 开始，也可以照着[小例子](docs/authoring.md)从头搭。

## 移走邮车，露出台阶

![左上是原图，右上是隐藏邮车图层，左下是重新绘制，右下标出了车影消失的地方](docs/remove.png)

只隐藏邮车那一层，地上会留个洞，车影也还在。把邮车从场景里移走再画一次，挡住的石阶和路面就露出来了，车影也跟着消失。

| 你想做什么 | 去哪里找 |
| --- | --- |
| 单独拿出一件道具，连被挡住的部分一起用 | `build/ink/parts/` |
| 用图层拼回原图，保留原来的阴影 | `build/ink/layers/` |
| 找到每件道具的摆放位置 | `build/ink/manifest.json` |
| 看移走邮车后的整张图 | `build/clear/frame.png` |

[完整部件和可见图层对照](docs/parts.png) · [同一场景的三种画法](docs/styles.png)

## 试试拆下风帆

```sh
python -m pixelscene compare examples/mill.py examples/mill.json --omit sails -s light -o build/mill
```

![磨坊原图、拆下风帆后的画面和变化图](docs/mill.png)

`build/mill/` 里有拆帆前后的两套图。右边的 `changes.png` 用青色标出露出来的建筑，紫色标出恢复透明的背景，橙色标出阳光重新照到的地方。

## 用 Codex 做场景

仓库自带 [PixelScene Skill](.agents/skills/pixelscene/SKILL.md)。在 Codex 里打开项目，就可以这样描述想画的场景。

> 用 $pixelscene 画一处黄昏的露台，窗里亮着灯，窗前摆一棵柠檬树和一盆雏菊。再给我一张移走柠檬树的图。

![露台](docs/terrace.png)　![移走柠檬树后的露台](docs/terrace-clear.png)

目前支持固定视角的静态场景。玻璃用颜色和纹理表现，不会透出背后的物体。

[相机、材质和灯光设置](docs/authoring.md) · [拆件对比说明](docs/authoring.md#在另一套场景上试验遮挡) · [测试结果与命令](docs/authoring.md#示例测试)
