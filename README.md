# PixelScene

用 Python 把三维场景渲染成分层像素图。几何不变，换一组光源，就能从白天切到黄昏。

项目灵感来自 [hyhmay/Pixel-Hub](https://github.com/hyhmay/Pixel-Hub)。

**示例美术临摹自《人格解体》，仅供研究，禁止商用。** 剔除《人格解体》相关内容后，Skill、渲染器和场景脚本可以商用。[使用条款](LICENSE.md)

![海港邮局，同一机位下的日光和黄昏](docs/pair.png)

## 车影不在邮车那一层

车影落在路面和台阶上。只隐藏邮车图层（中），车影还在，棋盘格标出透明缺口。

![从左到右依次为原图、只隐藏邮车图层、移走邮车后重新渲染的结果](docs/remove.png)

从三维场景移走邮车，重算遮挡和光照（右）。路面和台阶补全，车影消失。

[光照变化图](docs/light-gain.png)只比较移车前后都看得见的路面和台阶。橙色标出直射光增加的 647 个像素。

## 运行

```sh
python -m pip install -r requirements.txt
python -m pixelscene demo
```

推荐 Python 3.12。结果在 `build/ink/`。看整图打开 `frame.png`，取完整部件用 `parts/`，拼回原图用 `layers/`。

[场景写法](docs/authoring.md) · [拆件对照](docs/parts.png) · [三种画法](docs/styles.png) · [Codex Skill](.agents/skills/pixelscene/SKILL.md)
