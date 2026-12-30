# 室内模型库

复杂空间先读[弧梯、扶手与构件定位](../../../../docs/atelier.md)，再选用[结构件](../../../../pixelscene/architecture.py)和[室内细部](../../../../pixelscene/joinery.py)。下方基础件仍可搭配使用。

[实现](../../../../pixelscene/interior.py) · [完整布局](../../../../examples/lobby.py) · [原生 Blender 推车](../../../../examples/lobby_cart.py) · [灯光预设](../../../../examples/lobby.json)

每个函数接受一个 `Part` 并向其中添加三角面。每个需单独移动或导出的物件单独调用 `s.part`，使用唯一的英文小写 id。坐标取模型局部空间，X 向右，Y 远离镜头，Z 朝上。若自有色板覆盖同名材料，放在 `kit.palette(s)` 之后。建模单位和投影后的像素不等长。

```python
from pixelscene import Scene
from pixelscene import interior as kit

def build():
    s = Scene((240, 168), base=164, elevation=35)
    kit.palette(s)
    s.part("floor").box("stone", (0, 0, -4), (240, 110, 0))
    kit.wall(s.part("rear", (120, 106, 0)), width=240)
    kit.door(s.part("entry", (57, 101, 0)))
    kit.window(s.part("bay", (166, 101, 29)), height=66)
    kit.sofa(s.part("seat", (165, 47, 0)))
    kit.plant(s.part("fern", (93, 23, 0)), seed=8)
    return s
```

这段小配方可以搭配没有 `lamps` 的灯光文件。酒店预设的灯光依赖酒店的四个部件 id，不适合直接套到其他布局。

|函数|默认参数与锚点|取景检查|
|---|---|---|
|`wall`|`width=120, height=112, depth=8, panels=4`，正面墙脚中点|墙裙和顶线向负 Y 凸出。门窗向前预留 5 单位以上|
|`post`|`height=110, width=11`，柱脚中心|柱帽比柱身宽。查台边和柱脚落点|
|`stairs`|`width=86, rise=110, run=117, steps=13, carpet=True, rails=True`，下端中心|沿 +Y 上升。平台起点 `(0, run, rise)`。减小级数时同时复查步高|
|`rail`|`start, end, height=28, spacing=11`，两端为局部三维脚点|斜栏和水平栏都可用。楼梯已有扶手时不要重复加|
|`door`|`width=48, height=82`，门槛中心|门扇贴正面。实际通道要把墙拆成两侧墙垛和门楣|
|`window`|`width=65, height=78, columns=3`，窗台中心|亮窗为模拟背景。要让主光穿过，先在墙体留洞并移除实体背板|
|`sofa`|`seats=3`，地面中心|坐垫间距 28。留出沙发脚和前方茶几的空隙|
|`hearth`|`width=82`，炉底中心|灯放在炉口前。例中偏移 `[0,-38,24]`，核对周边接收面|
|`chandelier`|`radius=28, drop=42, arms=6`，天花吊点|灯泡约在 `z=11-drop`。不要与门牌、人物头部或栏杆相切|
|`counter`|`width=108`，地面中心|台面高 39。台灯、物品需要单独移动时另建部件|
|`plant`|`seed=4, height=46`，盆底中心|固定种子可复现，叶尖可再高约 7 个单位|

以上尺寸以示例验证。任意极端尺寸、无障碍通行、实时碰撞均未验证。成套摆放要一同移动各成员，组名只用来分类。修改过配方后必须重新按原尺寸看图。

## Blender 专属细节

配方可定义 `refine(bpy, objects, materials)`。工具在创建基础网格后调用它。`objects` 以部件 id 索引，`materials` 以配方材料名索引。给已有物件加倒角，或用 `bmesh` 建新物件。原生新件必须链接到当前场景、设置唯一的 `obj["part_id"]` 并使用注册材质。`obj["group"]` 和 `obj["order"]` 控制归组与等深次序。先直接读推车示例。纯 Python 的 `project` 只执行 `build()`。
