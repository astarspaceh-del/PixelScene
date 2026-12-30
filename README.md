# PixelScene

用 Python 把三维场景渲染成分层像素图。几何不变，换一组光源，就能从白天切到黄昏。

项目灵感来自 [hyhmay/Pixel-Hub](https://github.com/hyhmay/Pixel-Hub)。

**示例美术临摹自《人格解体》，仅供研究，禁止商用。** 剔除《人格解体》相关内容后，Skill、渲染器和场景脚本可以商用。[使用条款](LICENSE.md)

![海港邮局，同一机位下的日光和黄昏](docs/pair.png)

## 车影不在邮车那一层

阴影落在路面和台阶上。隐藏邮车图层，车影还在，车身的位置却空了。

![隐藏邮车图层与移除三维物件的区别](docs/remove.png)

从场景里移走邮车，重新计算遮挡和光照。路面和台阶露出 2,326 个像素。另有 647 个像素接收到更多直射光。

## 运行

```sh
python -m pip install -r requirements.txt
python -m pixelscene demo
```

推荐 Python 3.12。结果在 `build/ink/`。看整图打开 `frame.png`，取完整部件用 `parts/`，拼回原图用 `layers/`。

[场景写法](docs/authoring.md) · [拆件对照](docs/parts.png) · [三种画法](docs/styles.png) · [Codex Skill](.agents/skills/pixelscene/SKILL.md)
