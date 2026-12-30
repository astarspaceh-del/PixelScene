# 用 Blender 做一座可拆的酒店大厅

这套流程适合需要反复修改布局、观察白模和检查投影的静态场景。先看最终效果。下方保留未通过的草稿、同几何对照和全部复跑步骤。示例美术按[使用条款](../LICENSE.md)仅供非商业研究。

![酒店大厅原尺寸成图](studio/hotel.png)

## 在本机试一次

在仓库根目录安装 `python -m pip install -r requirements.txt`。本次实测使用 Windows、Python 3.12 和 Blender 4.5.18 LTS，Cycles 在 CPU 上运行。主 Python 需要 NumPy 和 Pillow，Blender 端使用自带的 Python、NumPy、bpy 和 mathutils。无需打开窗口、安装 MCP 或连接生图服务。

把 Blender 放进 PATH，或把环境变量 `PIXELSCENE_BLENDER` 指向本机的可执行文件。也可给 `blender` 和第一次 `review` 命令都加 `--executable "完整路径"`。只运行可信配方。Python 配方能执行代码，后台启动选项不提供沙箱。

### 1　看空间

```sh
python -m pixelscene blender examples/lobby_cart.py examples/lobby.json -s studio --transport studio --rays 24 --review -o build/inn01
```

默认在白模停下。打开 `build/inn01/clay.png`，对照同目录 `scene.blend`、`maps/depth.png`、`maps/normal.png`。先看二楼客房门和栏杆之间还能不能站人，再看楼梯顶端能否接上走廊，检查下层壁炉、前台和推车的轮廓。

|初稿，平台深 28 单位|修正后，平台深 80 单位|
|---|---|
|![初稿](studio/draft.png)|![修正](studio/clay.png)|

两版都用 35° 正交、480 × 320 取景。初稿用 [lobby_first.py](../examples/lobby_first.py)，栏杆紧贴房门，吊灯和栏杆叠在一起。修正版把平台前沿从 Y=206 移到 Y=154，梯口从 X=240 移到 X=288。前台钥匙架随之向前挪，避开挑台。这个对照同时改变布局和陈设，用来分析空间，不用来比较渲染器。

有问题时执行下面的退回命令，按实际观察替换文字。改配方或另存编辑后的工程，再用新目录起一版。这个操作与通过空间检查二选一。

```sh
python -m pixelscene review build/inn01 --stage space --reject --note "左边车架和盆底相切，需要错开"
```

### 2　看整景光照

只有白模读得清楚时才继续。以下每条命令的观察都必须按本次图片重写。

```sh
python -m pixelscene review build/inn01 --stage space --note "梯顶两侧能看见连续地面，推车轮子完整入画"
```

检查 `lighting.png`。这里显示中性表面的受光，便于把光照和固有色分开。`maps/visibility.png` 是太阳方向的可见度，结合 `cosine.png` 才能区分背光与投影。`ao.png` 越黑代表环境遮蔽越强。`local.png` 检查局部灯。

![中性表面的整景光影](studio/lighting.png)

[检查环境遮蔽](studio/ao.png) · [检查成图灰度](studio/gray.png)

|失败，桌灯落在灯罩内部|修正，光照到柜台和钥匙架|
|---|---|
|![漏光测试前](studio/miss.png)|![移出灯罩](studio/hit.png)|

两张局部光图来自同一轮中间布局。改变桌灯位置，调整吊灯和壁炉并增加钥匙架补光。注意左下接收面的变化。灯芯即使完全自发光，也未必照亮桌面。若这里失败，使用 `--stage light --reject` 加具体的 `--note`，修改灯光后重新开版。

### 3　看成图

```sh
python -m pixelscene review build/inn01 --stage light --note "柜台和两翼墙面能接到光，车架投影延伸到地砖上"
```

看 `frame.png`、`maps/gray.png`、`maps/five.png` 和 `detail10.png`。后者默认放大视窗中央。再看[推车局部十倍图](studio/cart10.png)和[单件](studio/trolley.png)。中间一版出现过茶几被画框切去脚、时钟被挑台挡住的情况，后来把画面基线从 332 改成 319，炉钟向前挪。保留栏杆细线断续这个局限。

```sh
python -m pixelscene review build/inn01 --stage finish --note "原尺寸能区分推车和柜台，栏杆窄缝在放大图仍有断续"
python -m pixelscene compose build/inn01 -o build/inn01-rebuilt.png
```

`review.json` 依次记录 space、light、finish 的观察和文件摘要。阶段不匹配、备注为空、已登记图片被改写都会停止。退回记为 `revision_required`。`reviewed` 表示本次操作者自查，用户是否接受由用户决定。命令能检查流程和产物，无法判断实际有没有看图。`--clay-only` 仅出空间稿。`--batch` 对已定稿配方直接导出，标记为 `unreviewed_batch`，不产生审阅通过记录。

## 同一配方，两个后端

这里两张图专用 [lobby.py](../examples/lobby.py)，都不含 Blender 原生行李车。相同灯光、画幅、35° 正交和 studio 画法，原始几何来自同一配方。Blender 建网格时会有浮点精度和面绕序差异。

|Python 深度图和屏幕邻域遮蔽|Blender BVH 射线和半球遮蔽|
|---|---|
|![轻量后端](studio/python.png)|![Blender 后端](studio/bvh.png)|

这组 480 × 320 输出的透明度逐格相同。RGB 各通道绝对差的平均值约为 2.36/255。看脚下、窗边和栏杆附近的暗部。两个版本上层平台都清楚，主构图的变化主要来自前面的空间调整。数字不能代替美术评价。

```sh
python -m pixelscene project examples/lobby.py -o build/control/geometry.npz
python -m pixelscene light build/control/geometry.npz examples/lobby.json -o build/control/light.npz
python -m pixelscene render build/control/geometry.npz build/control/light.npz -s studio -o build/control
python -m pixelscene blender examples/lobby.py examples/lobby.json -s studio --transport studio --rays 24 --batch -o build/control-bvh
```

## 从单件建立自己的房间

![从酒店独立导出的部件，含示例附加的窗景与炉钟](studio/kit.png)

[室内模型库及调用参数](../.agents/skills/pixelscene/references/interior.md)涵盖墙、柱、楼梯、栏杆、门、窗、沙发、壁炉、吊灯、柜台、盆栽。图中有些件包含大厅配方的附加细节。推车由 [lobby_cart.py](../examples/lobby_cart.py) 通过 `bmesh` 搭建，桌面和推车带倒角修改器。普通 `project` 仅执行 `build()`，不会执行 Blender 专属的 `refine`。

1. Blender 后台从配方建立可编辑的分组网格、材质槽、灯具和正交相机。可选 `refine(bpy, objects, materials)` 处理原生细节。取修改器求值后的网格，按世界坐标投影。白模由 Cycles 渲染，使用辅助面光看结构。
2. 最终像素保留 PixelScene 原生像素中心采样和等深次序。Blender BVH 在命中点计算四条太阳可见性射线、球面方向中朝外半球的短距环境遮蔽，以及到各灯的有限线段。整景和独立物件分别求光。Cycles 灰模和像素稿的照明模型不同。
3. `studio` 按表面坐标绘制材料，压缩高光、修正暗部，减轻受光边线。`-s ink`、`-s cluster` 和 `-s light` 也可用。`--samples` 控制白模采样，`--rays` 控制遮蔽候选方向数，`--threads` 控制 Blender CPU 线程。当前默认分别为 8、28、2。本页为旧版对照，显式指定 24 个方向与旧采样。新场景按[制作指南](atelier.md)使用 atelier。
4. `parts/` 保存独立完整件，`layers/` 保存整景可见像素。`manifest.json` 含锚点和遮挡。`maps/owner.png` 和 `material.png` 以 0 表示背景，其余值按 `studio.json` 中部件与色板顺序从 1 起算。深度图仅供目视，原始值在 `geometry.npz`。`light.npz` 可复用于换画法。

## 改模型、换灯和移除部件

在 Blender 中移动、编辑已生成的网格或加修改器，另存副本。重开只支持本流程生成并保留场景属性的工程，按配方相机、材质标识和灯光 JSON 重新求图。不要依赖手动编辑相机、任意节点材质、外部灯或未转换为网格的物体。部件局部灯按原点平移，不自动旋转偏移。`--omit` 仅作用于本次导出，下次仍需指明。删除或移走遮挡物时要重算接收面的光照。

```sh
python -m pixelscene blender build/inn01/scene.blend examples/lobby.json -s studio --transport studio --rays 24 --omit trolley -o build/inn02
python -m pixelscene render build/inn01/geometry.npz build/inn01/light.npz -s cluster -o build/inn-cluster
```

### 移除推车的实测

|原位|移除后重新求光|
|---|---|
|![推车挡住前台](studio/hotel.png)|![前台与地砖重新露出](studio/without.png)|

以上述旧版参数对酒店工程执行 `--omit trolley`。本次推车原可见的 2,024 格恢复了 1,316 格地面、708 格柜台。在两图共同可见且朝光余弦大于 0.1 的表面中，另有 569 格直射可见度增加。可用 [compare](../pixelscene/compare.py) 复核。两次审阅均已进入成图阶段后，在仓库根目录执行下列 Python 片段。

```python
from pathlib import Path
from pixelscene.compare import compare

def snapshot(folder):
    p = Path(folder)
    return p / "geometry.npz", p / "light.npz", p

report, removed, brighter = compare(snapshot("build/inn01"), snapshot("build/inn02"))
print(report["revealed"], report["direct"]["increased"])
```

验证用 `python -m unittest discover -s tests -v`。缺少 Blender 时会跳过真实后台集成用例。只用 CPU，不需要把工程、日志或任何私有素材上传。
