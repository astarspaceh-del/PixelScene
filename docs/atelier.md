# 用 Blender 制作分层像素场景

安装仓库的 Python 依赖，设置 `PIXELSCENE_BLENDER` 或把 Blender 加入 PATH。在仓库根目录运行受信任的场景配方。新项目建议使用默认的 `atelier` 光影与画法。

```sh
python -m pixelscene blender examples/lobby_cart.py examples/lobby.json --review -o build/room01
```

## 先确定可行走的空间

先看 `clay.png`。在原尺寸下顺着地板走到楼梯，沿每段踏面找到出口。检查梯下空间、门槛和平台的接缝。台阶断开时先改几何。看完才用 [review 逐步推进](studio.md)，每步记录实际观察。退回用 `--reject`，修正后另选目录。

[Draft](../pixelscene/architecture.py) 使用投影后的长度。X 向右，S 是落脚点在地面上的纵坐标，H 是离地高度，画面纵坐标为 S − H。它会按相机俯角与比例转换成三维顶点。用它控制画面上的高宽比，材质和光源仍作用于三维表面。

```python
from pixelscene import Scene, joinery
from pixelscene.architecture import Draft, quarter_stair

s = Scene((532, 300), base=300, elevation=35)
joinery.palette(s)
stair = Draft(s, "stairs", 120, 260, group="stairs")
path = quarter_stair(stair, 240, 260, 120, 64, 92, 18,
                     "oak", "walnut", "brass", "iron", "carpet")
x, depth, height = path[-1]
deck = Draft(s, "deck", x, depth, height)
deck.box("walnut", x, x + 230, depth - 54, depth + 22, height - 9, height)
joinery.panel_door(s, "door", x + 92, depth - 42, height, "12")
joinery.plant(s, "fern", x + 162, depth - 16, height, seed=17)
```

这段代码放进配方的 `build()`，最后返回 `s`。灯光 JSON 中的 `lamps` 只引用实际存在的部件。`joinery.palette` 会写入同名材质，先加载色板，再覆盖需要自定义的颜色。门牌使用[内置字形](../pixelscene/atelier/glyphs.py)中的数字和大写字母，留意标牌宽度。更多结构见 [joinery](../pixelscene/joinery.py) 和[室内模型库](../.agents/skills/pixelscene/references/interior.md)。

## 检查接地与光影

看 `lighting.png`、`maps/ao.png` 和 `maps/local.png`。主光应跨过相邻物体，栏杆影要落到接收面。灯芯发亮但附近全黑时，先查光源是否藏入灯罩。默认采样包含三个主光方向、28 个环境遮蔽候选方向和有限距离的局部灯光。光源偏移使用三维局部坐标。需要远景衰减时在灯光 JSON 增加 `"atmosphere": {"start": 140, "span": 480, "color": [72,94,123]}`，距离沿世界 Y 轴按相机比例折算，跨度须为正数。

## 再处理材质与细节

- 用 `s.material("trim", "bd9257", finish="gilt")` 显式选用绘法。支持木纹、拼花地板、玻璃反光、铜锈、石材、绒布、积雪和成簇植被等，见[完整名称](../pixelscene/atelier/palette.py)。室内铺地用 `flagstone`，局部覆雪用 `snow_cobble`。
- `Draft.mark` 或 `Part.decal` 把笔触锚定到部件，只在该件与指定材质同时可见的像素上落笔。适合门牌、书页、玻璃远景。笔触大小按原生像素固定，大幅变换视角或缩放后要复查。旧画法不读取这些笔触。
- 在原尺寸对照 `frame.png` 和 `maps/gray.png`，再用 `detail10.png` 查断线。若字牌被吊灯挡住，先调整灯与门的位置。纹理盖住通路时降低大面的对比。
- 同一组缓存可试 `atelier-ink` 的选择性描边、`atelier-cluster` 的成簇限色或 `atelier-light` 的冷暖明暗。只比较画法时不要重算光照。

```sh
python -m pixelscene render build/room01/geometry.npz build/room01/light.npz -s atelier-ink -o build/room-ink
```

`parts/` 存独立完整件，`layers/` 存可见层。移动物件后重新投影和照明，以免原位置残留阴影。要复用旧版 Blender 采样和画法，显式指定 `--transport studio --rays 24 -s studio`。
