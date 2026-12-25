# Blender 住宅样板间重建 · 三维模型与网页展示

**从一张户型图与一组空间参考图出发，用 Blender Python 重建的一个可漫游、可编辑、可继续深化的概念样板间。**

> 本作品是依据平面图与视频截图进行的视觉概念重建，用于设计沟通与三维展示；墙体、门窗、家具、材质均为推定，不是测绘、施工图或竣工模型。

## 先看什么

| 入口 | 内容 |
|---|---|
| [index.html](index.html) | **主汇报**：自包含 HTML，图片已内嵌，双击即可离线打开；带目录、滚动进度和 9 张图灯箱。 |
| [renders/00_contact_sheet.jpg](renders/00_contact_sheet.jpg) | 9 张成片的总览接触表。 |
| [baisha_jiaxu_model.blend](baisha_jiaxu_model.blend) | **可编辑源文件**：完整几何、灯光、材质节点、相机和集合分层。 |
| [baisha_jiaxu_model.glb](baisha_jiaxu_model.glb) | **通用交换模型**：仅网格与基础材质，适合导入网页、实时引擎或其他 DCC 软件。 |
| [baisha_jiaxu_cutaway.glb](baisha_jiaxu_cutaway.glb) | **无顶剖切模型**：离地约 1.35 m 剖切，适合户型解读、体块推敲和实时预览；完整灯光与程序纹理仍以原工程为准。 |
| [renders/](renders/) | 9 张高清 PNG 成片及对应高质量 JPG 副本。 |
| [analysis/render_manifest.json](analysis/render_manifest.json) | 9 个机位的尺寸、采样、位置、朝向、镜头和曝光清单。 |
| [analysis/model_stats.json](analysis/model_stats.json) | 模型对象、面数、集合和导出的统计。 |
| [analysis/cutaway_stats.json](analysis/cutaway_stats.json) | 剖切模型的对象、材质、贴图与剖切统计。 |
| [examples/baisha_jiaxu_geo_demo/](examples/baisha_jiaxu_geo_demo/) | **CesiumJS 地理落位示例**：把两版 GLB 按 1:1 米制比例放进白沙洲 WGS 84 卫星影像，可切三视角与剖切／全彩。 |

## CesiumJS 地理落位示例

[examples/baisha_jiaxu_geo_demo/README.md](examples/baisha_jiaxu_geo_demo/README.md) 是可独立运行的 CesiumJS 1.148.1 示例，完整保留本地运行时、两套 GLB、桌面／移动验收截图和 `qa_site.py`。在示例目录运行 `serve.cmd`，或执行：

```powershell
python -m http.server 8787 --bind 127.0.0.1
```

然后打开 <http://127.0.0.1:8787/>。这是本地静态文件服务，不是后端；Cesium 与 GLB 均为本地资源，卫星底图需联网加载 Esri World Imagery。坐标来自公开资料换算，仅为概念级落位，不是测绘成果。可复用的定位代码、GLB 包围盒审计脚本、Playwright 验收脚本与流程说明收录在 [配套 Skill](skill/blender-house-reconstruction/SKILL.md)。

## 页面预览

以下截图取自实际运行的 [index.html](index.html)：桌面端 1440×1000，移动端 390×844。为保持 README 的通用表述，截图时只隐藏了悬浮项目字标、封面案例副标题与面积统计；页面内容、成片、配色与排版均未改动。点击图片可查看原尺寸。

| 首页 · 开场 | 空间漫游 · 客厅 |
|:---:|:---:|
| [![首页：暖木客厅与开场标题](docs/showcase/01_home.png)](docs/showcase/01_home.png) | [![空间漫游：客厅里的弧形沙发、书架与暖光](docs/showcase/02_living.png)](docs/showcase/02_living.png) |
| **餐厨 · 第二客厅** | **剖切轴测 · 看清空间关系** |
| [![餐厨近景：U 型厨房、岛台长桌与玻璃吊灯](docs/showcase/03_kitchen.png)](docs/showcase/03_kitchen.png) | [![剖切轴测：去掉天花后的住宅体块与家具落位](docs/showcase/04_cutaway.png)](docs/showcase/04_cutaway.png) |
| **材质色谱 · 温柔但有层次** | **移动端 · 同样的阅读体验** |
| [![材质色谱：奶油白、燕麦色、洞石灰、浅橡木等八个色样](docs/showcase/05_palette.png)](docs/showcase/05_palette.png) | [![移动端首页：窄屏单列排版](docs/showcase/06_mobile.png)](docs/showcase/06_mobile.png) |

截图由 [scripts/capture_readme_showcase.py](scripts/capture_readme_showcase.py) 生成，存放在 [docs/showcase/](docs/showcase/)。

## 设计概念

- **整体气质**：奶油原木的安静底色，叠加香槟金、蜂蜜色木饰面与少量橄榄绿 / 豆沙粉，以日落暖光统一客餐厅、卧室与书房。
- **空间重点**：开放式客餐厨是全屋的社交核心；U 型厨房配大理石纹岩板、弧形岛台与软包长凳；客厅以低矮弧形沙发围合圆石茶室；卧室与卫浴延续同一套暖色调。
- **视觉叙事**：客厅全景 → 餐厨氛围 → 餐桌、书房近景 → 主卧、次卧、卫浴 → 去顶正交俯视 → 无顶轴测剖切。俯视图用于读取平面关系，轴测图用于一眼看懂体块，其余为 16:9 室内透视。
- **剖切版本**：在离地约 1.35 m 的剖切面去掉天花、灯饰、门扇、窗帘、吊灯、局部墙面挂画与镜面；保留墙体轮廓、通顶柜体及主要家具。两版 GLB 来自同一套 `.blend`，不是另一套户型。

## 模型数据

| 指标 | 数值 |
|---|---:|
| Mesh objects | 1,446 |
| Vertices | 25,737 |
| Polygons | 22,959 |
| Material slots（BLEND） | 85 |
| Lights | 17 |
| Cameras | 8 |
| Collections | 13 |
| Render shots | 9 |
| GLB size | 11,717,876 bytes（约 11.2 MB） |
| Cutaway GLB size | 7,080,712 bytes（约 6.8 MiB） |
| BLEND size | 约 11.0 MB |

场景按 `Architecture / Bespoke_joinery / Study_joinery / Kitchen / Furniture / Soft_furnishings / Decor / Artworks / Doors / Glazing / Ceilings / Lighting / Rugs` 分 13 个集合；对象与材质都有语义化命名，便于继续改。

## 成片清单

| 文件（PNG / JPG 同名） | 画面 | 尺寸 | 采样 |
|---|---|---:|---:|
| `01_hero_living` | 客厅主视觉：书架、圆弧沙发、阅读椅、圆几与暖光 | 1600×900 | 64 |
| `02_kitchen_dining` | 餐厨：U 型奶油色柜体、岩板餐桌、岛台长凳、玻璃吊灯 | 1600×900 | 56 |
| `03_dining_detail` | 餐桌近景：花艺、餐具、软包长凳与黄铜细节 | 1500×900 | 48 |
| `04_master_bedroom` | 主卧：木饰面、软包床头、床尾端景 | 1600×900 | 56 |
| `05_secondary_bedroom` | 次卧：暖木、奶油软装与书桌 | 1600×900 | 48 |
| `06_study_nook` | 开放式书房：通顶书墙与窗前阅读角 | 1600×900 | 56 |
| `07_bathroom` | 卫浴：石纹墙地、壁龛、镜柜与暖光 | 1500×900 | 48 |
| `08_cutaway_plan` | 去顶俯视：三房、两卫与开放公区的关系 | 1400×1400 | 48 |
| `09_cutaway_iso` | 无顶轴测：1.35 m 剖切面下的住宅体块与家具落位 | 1600×1200 | 64 |

全部透视照片为 Cycles 渲染，色彩管理为 AgX / Medium High Contrast。俯视图临时隐藏了 `Ceilings` 与 `Lighting` 两个集合；轴测图由 `scripts/s09_cutaway_preview.py` 在剖切版模型上使用独立工作室灯光渲染，未写回模型文件。其余为完整场景。精确机位参数见 [analysis/render_manifest.json](analysis/render_manifest.json)。

## 剖切版模型

`baisha_jiaxu_cutaway.glb` 由 `scripts/s08_cutaway_export.py` 直接从彩色版导出：

- 剖切高度默认 1.35 m（可用环境变量 `CUT_HEIGHT` 调整）；墙体和门窗构件在剖切面截断，超过剖切面的对象移除。
- 移除约 216 个对象：天花 / 洞口收口、窗帘、吊灯、门扇、局部挂画、墙镜、电梯厅与灯光相机。余下 1,255 个网格对象。
- 保留 66 个材质、4 张图像纹理；GLB 内无缺失基础色。和彩色版一样，GLB 只承载网格、基础色与少量图像纹理，不包含 Blender 程序节点、灯光或相机。
- 可编辑的剖切场景另存为 `baisha_jiaxu_cutaway.blend`；原 `baisha_jiaxu_model.blend` 未被修改。

预览轴测成片为 `renders/09_cutaway_iso.png`。如要重出预览：

```powershell
$env:CUTAWAY_PREVIEW_OUT = 'E:\github_star_project\ai_model_demo\baisha_jiaxu_sample\renders\09_cutaway_iso.png'
blender -b --factory-startup baisha_jiaxu_cutaway.blend --python scripts/s09_cutaway_preview.py
```

## 视觉报告说明

报告 `index.html` 约 4.0 MB，**没有外部字体、CDN 或图片链接依赖**；9 张 JPG 以 base64 内嵌，用浏览器打开就能演示。页面自带的交互：

- 顶部章节导航与滚动进度条
- 9 张成片点击放大，支持上一张 / 下一张与 Esc 关闭
- 1440 px 桌面与 390 px 手机宽度检查过，无横向溢出、无控制台错误

报告模板在 `scripts/report_template.html`，图片由 `scripts/build_report.py` 装配。修改模板后执行：

```powershell
python scripts/build_report.py
uv run --python 3.13 --with playwright python scripts/preview_report.py
```

QA 预览截图保存在 `analysis/report_*.png`；其中 `report_full.png` 是整页长图，`report_mobile_top.png` 是手机首屏。

## 配套 Skill：可复用的重建管线

这次从户型图到最终汇报的完整方法，已经沉淀为个人技能 `blender-house-reconstruction`：

- 本机 DSH 技能库：`E:\github_star_project\dsh-home\skills\blender-house-reconstruction\SKILL.md`。
- 随仓库备份：[skill/blender-house-reconstruction/SKILL.md](skill/blender-house-reconstruction/SKILL.md)。
- `references\pipeline-notes.md` 记录本次尺度口径、建模与材质踩坑、GLB 颜色回退、剖切导出和报告 QA。
- `references\cesium-glb-geolocation.md` 记录把 GLB 按米制比例放回 WGS 84 卫星地图的完整流程：GLB 世界包围盒审计、ENU 模型矩阵、双模型切换、相机预设和浏览器验收。
- `references\scripts\` 收录建模、导出、报告与地理落位的参考脚本和模板；其中 `inspect_glb_geo.py`、`cesium_geo_placement.js`、`qa_cesium_site.py` 可直接复用到别的住宅 GLB。
- `references\sample-output\` 收录 manifest、模型统计与 Cesium placement 样本。

技能的核心顺序是：**证据地图 → 程序化搭建 → 灯光成片 → 颜色回退导出 → 剖切衍生 → 自包含汇报**；可选再接 **CesiumJS 地理落位**，把同一套 GLB 以 1:1 米制比例放回卫星影像街区。重新套用时先改脚本里的 `ROOT`、本项目专属尺寸和材质名；地理落位另需可信的 WGS 84 锚点，没有控制点时必须标注「概念落位 / 非测绘成果」。

## 目录结构

```text
baisha_jiaxu_sample/
├─ index.html                      ← 先打开这里
├─ baisha_jiaxu_model.blend        ← 可编辑源文件
├─ baisha_jiaxu_model.glb          ← 通用交换模型
├─ baisha_jiaxu_cutaway.blend      ← 无顶剖切版源文件
├─ baisha_jiaxu_cutaway.glb        ← 无顶剖切版 GLB
├─ renders/
│  ├─ 00_contact_sheet.jpg
│  ├─ 01_hero_living.{png,jpg}
│  ├─ 02_kitchen_dining.{png,jpg}
│  ├─ 03_dining_detail.{png,jpg}
│  ├─ 04_master_bedroom.{png,jpg}
│  ├─ 05_secondary_bedroom.{png,jpg}
│  ├─ 06_study_nook.{png,jpg}
│  ├─ 07_bathroom.{png,jpg}
│  ├─ 08_cutaway_plan.{png,jpg}
│  └─ 09_cutaway_iso.{png,jpg}
├─ assets/textures/                ← 用户提供的装饰画与 pegboard 贴图
├─ docs/showcase/                  ← README 用的页面截图（桌面与移动端）
├─ scripts/                        ← 生成、渲染、导出与报告脚本
├─ analysis/                       ← 机位清单、模型统计、QA 截图与过程草稿
├─ examples/baisha_jiaxu_geo_demo/  ← CesiumJS 1:1 地理落位交互示例（可独立运行）
├─ skill/blender-house-reconstruction/  ← 可复用的专属 Skill 与参考脚本
└─ README.md
```

## 如何继续修改 / 重建

- **继续改模型**：打开 `.blend`，按集合找到对象改名、替换材质或调整灯光。当前活动相机是 `CAM_01_living`，场景以 1600×900、64 样本为工作默认。
- **重新渲染**：在 Blender MCP 的 Python 上下文里执行 `scripts/s06_final_render.py`。可先设置全局 `BS_SHOT_SELECT = ['top']` 或机位序号列表做局部出图；全部渲染会写入 8 个 `CAM_*` 相机。
- **重新导出彩色版**：执行 `scripts/s07_export.py`。GLB 的 PBR 贴图来自 Blender 材质节点可能被简化，程序化噪声、部分透射和复杂混合在 GLB 中不等同于 `.blend` 的 Cycles 外观。先看渲染成片，实时引擎效果以实际导入为准。
- **重新生成剖切版**：使用 Blender 的无界面模式执行 `scripts/s08_cutaway_export.py`，设置 `CUT_HEIGHT` 可改剖切高度；可再用 `scripts/s09_cutaway_preview.py` 出轴测图。原模型文件不会被覆盖。
- **重新做统计清单**：`python scripts/build_manifest.py`（需 Pillow）会核对每个 PNG 的尺寸并重写机位清单。
- **重做接触表**：`python scripts/build_contact_sheet.py`（读取 `renders` 内的 9 张 PNG）。
- **路径提醒**：`bs_common.py` 和舞台脚本中的 `ROOT` 是当前工程绝对路径。若移动或重命名目录，请先统一改这些路径，再运行 Blender 脚本。

## 边界与已知取舍

- 面积仅作为原始资料的展示语境，不作为精确口径；模型外轮廓与房间分隔根据平面图图像近似，不是精确测绘。
- 空间里保留了三卧、两卫、开放式书房、客餐厨与阳台；次要衣柜等影响通行的道具被移除，动线以观感和成片为先。
- 材质是程序化与贴图混合的视觉近似：奶油色岩板、暖木、织物、黄铜、微水泥等不承诺与实物一一对应。
- GLB 不包含灯光、相机和完整 Blender 节点网络；如需原汁原味的暖光与透射，请使用 `.blend` 并在 Blender Cycles 中渲染。
- 原始素材属于原权利人；本工程仅作为概念设计练习与汇报展示使用。
