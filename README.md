# PixelScene

用 Python 把三维场景渲染成分层像素图。几何不变，换一组光源，就能从白天切到黄昏。

项目灵感来自 [hyhmay/Pixel-Hub](https://github.com/hyhmay/Pixel-Hub)。

**示例美术临摹自《人格解体》，仅供研究，禁止商用。** 剔除《人格解体》相关内容后，Skill、渲染器和场景脚本可以商用。[使用条款](LICENSE.md)

![海港邮局，同一机位下的日光和黄昏](docs/pair.png)

## 用 Blender 做室内场景

新场景默认使用 `atelier`。先搭体块、平台和前后关系，再检查投影与局部灯，最后按材质完成像素绘制。支持弧梯、连续扶手、拱券、护墙板、门牌与种植盆。见[制作与复用指南](docs/atelier.md)。

下图保留早期 `studio` 画法，复跑旧效果请加 `-s studio --transport studio --rays 24`。

![酒店大厅，480 × 320 原尺寸](docs/studio/hotel.png)

用 [11 种室内模块](.agents/skills/pixelscene/references/interior.md)布置酒店，加入 Blender 原生行李车和倒角，再检查楼梯、平台和灯光。新场景默认分三步看图。先看空间白模，再看整景光影，最后看材质与像素成图。任何一轮都能退回修改。

安装下方 Python 依赖，将 Blender 加入 PATH 或设置 `PIXELSCENE_BLENDER` 为可执行文件路径。在仓库根运行以下命令。

```sh
python -m pixelscene blender examples/lobby_cart.py examples/lobby.json -o build/inn01
```

首轮停在 `build/inn01/clay.png`。打开白模，再按[逐步出图指南](docs/studio.md)继续。指南含失败稿、两种后端的同场对比、可编辑工程和拆件说明。使用 Codex 时请读取[项目 Skill](.agents/skills/pixelscene/SKILL.md)和[美术知识库](.agents/skills/pixelscene/references/art-direction.md)。

## 车影不在邮车那一层

车影落在路面和台阶上。只隐藏邮车图层（中），车影还在，棋盘格标出透明缺口。

![从左到右依次为原图、只隐藏邮车图层、移走邮车后重新渲染的结果](docs/remove.png)

从三维场景移走邮车，重算遮挡和光照（右）。路面和台阶补全，车影消失。

[光照变化图](docs/light-gain.png)只比较移车前后都看得见的路面和台阶。橙色标出直射光增加的 647 个像素。

## 运行轻量示例

海港邮局只需要 Python 依赖，可以在没有 Blender 的环境中运行。

```sh
python -m pip install -r requirements.txt
python -m pixelscene demo
```

推荐 Python 3.12。结果在 `build/ink/`。看整图打开 `frame.png`，取完整部件用 `parts/`，拼回原图用 `layers/`。

[场景写法](docs/authoring.md) · [拆件对照](docs/parts.png) · [三种画法](docs/styles.png) · [Codex Skill](.agents/skills/pixelscene/SKILL.md)
