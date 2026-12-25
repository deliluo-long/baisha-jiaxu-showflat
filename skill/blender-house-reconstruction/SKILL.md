---
name: blender-house-reconstruction
description: 从户型图、室内视频截图或参考图，在 Blender 里重建可编辑的住宅样板间，并交付汇报成片、彩色 GLB、1.35 m 剖切式无顶 GLB、HTML 汇报，以及用 CesiumJS 把 GLB 按 WGS 84 落进卫星地图的交互网页。Use when the user asks to rebuild a house / show-flat / interior in 3D from a floor plan or video, make a cutaway or dollhouse GLB, repeat a Blender+Cycles+GLB export workflow, or geolocate a GLB in CesiumJS with a metric-scale interactive map.
---

# Blender House Reconstruction

把一个 2D 户型或一组室内参考影像，做成一套**可编辑、可渲染、可便携、可汇报**的住宅三维模型。默认走「奶油原木 / 暖光样板间」语境，但阶段的顺序同样适用于其他风格。

> 不是测绘，不是施工图。平面图与视频只能支撑**概念级视觉重建**。凡未明确标注的尺寸、墙厚、门窗洞口与材质都是推定，交付时必须写明口径。

## 何时使用

- 用户给户型图、样板间视频或参考截图，要求用 Blender 建模、做渲染或转 GLB。
- 用户要「剖切式住宅」「无顶轴测」「Dollhouse GLB」「去掉天花看清户型」。
- 需要复现本仓库的流程：证据提取 → Python 程序化建模 → 灯光成片 → 颜色保留导出 → 剖切衍生 → 自包含 HTML 汇报。
- 已有住宅 GLB，要求「放回真实街区 / 卫星影像 / 地图里看看」，或用 CesiumJS 做带剖切切换、视角预设和坐标依据弹窗的交互 demo。
- 需要恢复「GLB 变白」「MCP 断开」「渲染降噪 OOM」「报告模板图文不一致」等常见故障。

不适用：施工图级 BIM、实测点云、游戏硬表面、数字孪生城市级 GIS。若用户只有意向文字，没有平面尺度依据，先要求标尺或说明只能做风格概念模型；若没有可信地理锚点，只能做非地理的 GLB 预览，不能硬塞一个坐标。

## 先要的材料

1. **户型图**：优先有房间名、轴线尺寸、总面积；没有标尺就只做比例假设。
2. **参考视频或截图**：户型、材质、灯光、家具陈设分别记录。视频用 `ffprobe` 查时长后以 2 秒步长抽帧，再抽近景。
3. **已有工程（可选）**：`.blend` / GLB / 渲染图。先读统计、对象命名、集合与材质，不要一上来重做。
4. **交付口径**：是否要可编辑 `.blend`、彩色 GLB、剖切 GLB、HTML、GitHub、skill。
5. **地理落位资料（仅做 Cesium demo 时）**：至少要有 WGS 84 锚点及来源；若有 BD-09 / GCJ-02 值，要同时保留原始字段和换算假设；有条件的再给一个独立检索参照点。没有坐标就先别把「真实落位」写进交付。

把事实与假设分开：例子项目只确认了原始资料标注的 **102–103㎡** 与房间名；长宽、墙厚和家具尺寸是从图上近似推出，不能写成实测。

## 工作流

### 0. 环境与探测

- Blender 4.5 LTS：`E:\github_star_project\blender-4.5.18-windows-x64\blender.exe`（例子环境）。先看 headless 能否开文件。
- 在本机 DSH / MCP 方案里，`mcp-for-blender` 的 addon 监听 `127.0.0.1:9876`。从 DSH bundle `E:\github_star_project\dsh-blender-mcp` 启动，不要另起进程。
- 交互式 Blender **不要**加 `--factory-startup`，它会让已启用的 addon 不加载，MCP 握手失败。
- 需要重置场景时，用自写的 `reset_scene()` 删除对象，不要 `bpy.ops.wm.read_factory_settings()`——后者会破坏 live addon。
- headless 渲染 / 导出 / GLB 导入验证可以放心用 `-b --factory-startup`；它们和实时 MCP 进程互不依赖。
- `get_addon_status` 说库和生成器关着，不等于不能建模。内置 meshes、材质节点、灯光、相机与 Cycles 足够，别为了「打开功能」乱改权限。
- 读大文件、构建和渲染都用脚本落盘，MCP 只负责执行与查状态；执行后检查 stdout 与 render 输出。

### 1. 证据地图与尺度

1. 先用 `read_image` 看户型；记下原始像素点上的墙线、房间、家具。用 red mask/blue grid overlay 辅助判断，但**标注图层不是原始资料**。
2. 从户型数字和图上墙长求统一比例；选择地面原点，写清 `x=(px-x0)*s`、`y=(y0-py)*s`。
3. 先做 2D 面积清单：每个空间的 x/y 边界、用途、推定的门与窗。把冲突列出来（比如图上画的床摆不进真实开间）。
4. 视频抽帧：每 2 秒一帧打 contact sheet；对厨房、餐边柜、书房、两个卫生间、主卧、次卧分别做近景帧。
5. 看到什么写什么：**有明确证据才落细节**。例如黑色蒸烤箱、U 型厨房、暖光书架、椭圆石茶几、竖向长虹玻璃、弧形墙裙、公共卫生间小窗。

### 2. 程序化搭建

使用连续、可重放的 Python 阶段脚本，不要一次性 1,400 个对象全堆在一个文件：

1. `s02_shell.py` 壳体：地面、墙体、门窗洞、天花与窗帘盒、主要固定柜体。
2. `s03_joinery.py` 定制柜：鞋柜、餐边柜、厨房 U 型柜、书架、衣柜。为后续家具留好灯带空间。
3. `s04_furniture.py` 家具：沙发、单椅、茶几、餐桌椅、长凳、床、书桌、卫浴洁具。
4. `s05_lighting.py` 灯：太阳、区域光、暖色点光、柜内 strip light。
5. `s06_final_render.py` 机位与出图；`s07_export.py` 彩色 GLB；`s08`/`s09` 是剖切衍生。

程序化建模的可用约定（见 `scripts/bs_common.py`）：

- `ROOT`、collection 名、材质名都语义化；颜色槽、灯组、软装、玻璃分组。
- 常用 helper：`box(name, loc, size, mat, bevel)`、`cyl(name, loc, radius, depth, mat)`、`sphere`、`plane_wave_curtain`、`add_area`、`add_point`、`strip_light`、`save_blend`。
- 每个小阶段后 `save_blend()` + 至少一张低分辨率预览；先看构图、通行、比例，再堆细节。
- 新材质必须先加入 `setup_materials()`。拼错的 mat 名称会在 100 个对象之后才 TypeError 爆掉；失败后从 `reset_scene()` 重跑，不要在残局上叠对象。
- 不要用未定义材料的名字写 `cyl(... "ceramic_cream")` 这种；例子中补上材质后还需重新执行 `s02 → s03` 全段。
- 测试过 `mcp__blender__execute_blender_code` 的脚本执行环境里，helper 定义用 `exec(compile(...))` 或写在共享脚本文件里重新 import；不要把上一调用的局部函数当持久状态。
- 集合 / 对象计数会帮助确认「改的是不是当前场景」。例如完整室内：1446 mesh、85 材质槽、17 lights、8 cams、13 collections。

### 3. 灯光与成片

- 先 uniform 预览，确认所有墙洞、门洞、家具没有穿模或挡路；再调 warm light。
- 暖样板间可用：世界光 strength ~0.7、太阳 ~2.6、区域光 10 个、吊灯点光；AgX / Medium High Contrast；最终曝光按画面定。
- 例子用 `scene.view_settings.exposure=0.25` 得到奶油暖色且不糊；曝光 1.1 会过曝。中介机位用 56spp，特写 48spp，hero 64spp。
- 降噪器在 1600×1200 可能 `OpenImageDenoise error: out of memory`。风险场景直接 `scene.cycles.use_denoising=False`，用 24 spp 预览、64 spp 终稿，别反复重试到爆。
- 渲染前检查相机、目标、焦段/正交尺度、曝光、输出文件名都在运行配置里；分开函数参数和渲染刚体。

### 4. 输出 GLB 的颜色必须恢复

glTF 导出器不认 Blender 的任意程序节点链。不做处理会得到一整套白色 / 灰默认材质的 GLB。

在导出前为每个材质做「基础色回退」：

1. 找 `OUTPUT_MATERIAL` → `surface`，或 fallback 到 `Principled BSDF`。
2. 沿 `Base Color` 的 link 到上游 `MIX` / `TEX_*` / `RGB`，取能代表颜色的常量或平均值；给 `Principled BSDF` 的 `Base Color` 连上它。
3. 设 `mat.diffuse_color=(r,g,b,1)`；glTF exporter 会优先记录 base color。
4. 图像纹理可保留，程序化 noise / bump 在 GLB 里会丢，这是正常取舍，**必须在交付里说明**。
5. 导出：`export_apply=True, export_yup=True, export_materials='EXPORT', export_cameras=False, export_lights=False, export_extras=True`；对全场景可用 `use_selection=True` 配合只选 MESH。
6. 导出后 round-trip：用干净的 `-b --factory-startup --python` 导入 GLB，打印 `meshes / materials / images / cameras / lights`，检查 plane baseColorFactor 不为白，必要时渲染一张色彩验证图。例如原彩 GLB：1446 meshes，76 materials，7 textures。

### 5. 剖切式 GLB

用户说「剖切式住宅」「沿用原制作效果」时，不要只给原本的俯视 PNG；要从同一模型**另存**一个去顶的便携 GLB：

- 复制工作场景 `.blend` 再改，**永不覆盖原工程**。
- 削切高度从所在场景地面算：默认 1.35 m；墙、门洞、玻璃等只在切面以下保留，**保留通顶柜体与家具的垂直高度**，这样仍有空间识别度。
- 移除：整个 `Ceilings`、`Lighting`、门扇、窗帘、吊灯、墙上的挂画、墙镜、电梯厅/室外公区等内容。
- 对每对象用 world-space z bounds：`min_z>=cut` 删除；`max_z>cut` 则将顶点或对象 z 缩到切面；不要只是隐藏——GLB 需要真实几何。
- 例子统计（透明把握）：剖切 1.35 m 后 `removed=216`、`trimmed=71`、`meshes=1255`、`materials=66`、`textures=4`，GLB 7,080,712 bytes；仍与彩色原版共用程序化/贴图 PBR 回退。
- 没有灯的剖切 GLB 若用于 hero 图，可在单独的预览脚本里搭 studio floor + 圆角 plinth + 3 个 area lights + orthographic（4:3） camera，渲染后不写回模型。
- 例子最后：`renders/09_cutaway_iso.png` 1600×1200 64spp 无 denoise；`s08_cutaway_export.py` / `s09_cutaway_preview.py` 可复跑。Round-trip 验证应读出 1255/66/4。

### 6. CesiumJS 地理落位（把 GLB 放回街区）

当交付包含「把住宅 GLB 按真实世界尺度放进卫星地图」的网页时，按 [cesium-glb-geolocation.md](references/cesium-glb-geolocation.md) 做。核心顺序：

1. **先审 GLB 的米制世界包围盒**：运行 `python references/scripts/inspect_glb_geo.py house_cutaway.glb --yaw-degrees -90 --lift-meters 0.25 --json-out analysis/cesium_cutaway_placement.json`。必须叠加节点 `translation/rotation/scale`；不要直接把 `accessor.min/max` 当整屋尺寸，也不要因为 glTF 写着米就直接声称是实测。
2. **确认锚点口径**：只把 WGS 84 经纬度传给 Cesium。BD-09 → GCJ-02 → WGS 84 一类换算要写出来源、假设和与独立参照点的距离／方位检查；没有控制点就标「概念落位 / 非测绘成果」，页面和 README 都要写。
3. **用统一矩阵落位**：把 `references/scripts/cesium_geo_placement.js` 放到页面里。`createSite` 在 WGS 84 锚点建 ENU；`buildModelMatrix` 只做 `Rz(yawDegrees)` 与平移 `(-centerEastMeters, -centerNorthMeters, +liftMeters)`，**不加 scale**。白沙的默认 `yaw=-90°` 对应 `east=+glTF.x / north=-glTF.z / up=+glTF.y`；`inspect_glb_geo.py` 会直接给出 `placement` 配置。若换 Cesium 版本、forwardAxis 或 Blender 根旋转，先用俯视截图和 `boundingSphere` 复验轴，不要迷信 −90°。
4. **两版 GLB 共用一份矩阵与原点**：白沙 `centerEastMeters=5.55`、`centerNorthMeters=5.11`、`liftMeters=0.25`、`yawDegrees=-90`。剖切与全彩各自裸包围盒中心不同，切换时仍必须共用同一矩阵，否则墙体会跳位。切换只改 `model.show`，不要重复加载；`liftMeters` 是展示偏移，不是实测高程。
5. **页面骨架**：CesiumJS 与两个 GLB 本地静态托管，通过 `python -m http.server 8787 --bind 127.0.0.1` 访问，不能 `file://`。这是静态文件服务，不是后端。用 WGS 84 椭球面（`EllipsoidTerrainProvider`）落位；Esri World Imagery 等底图保留署名，影像瓦片等待设 ~5.5 s 上限，断网时本地地球与模型仍要可用。
6. **视角与交互**：`computeCameraView` 用 `distanceMeters / headingDegrees / pitchDegrees / targetHeightMeters` 生成街区、地块、俯瞰三套机位；可加来源弹窗、外轮廓虚线和默认自动落到地块的飞行动画。用 `?view=site&model=cutaway` 这类查询参数关闭自动动画并复现视图。
7. **浏览器验收**：用 `references/scripts/qa_cesium_site.py --base-url http://127.0.0.1:8787/ --check-auto-dive` 跑桌面 1440×900、移动 390×844；断言 HTTP 200、无横向溢出、三视角／两模型切换、来源弹窗、默认自动飞行、控制台错误 0，再看截图确认外轮廓、墙体与模型完全对齐。

### 7. HTML 汇报与交付

- 报告用 `report_template.html` + `build_report.py`：把 JPG 转 base64 内嵌生成**单文件** `index.html`，可离线双击，不依赖 CDN。改模板后必须重建，不能只改 html。
- 报告结构：封面（real render）/设计理念/空间漫游/俯视或轴测/材质色谱/模型数据与文件入口/结尾。
- 所有数字必须从模型统计或实际字节生成后写入：网格数、材质数、灯光、渲染帧数、GLB 大小。`render_manifest.json` 以实际尺寸校验，不硬编。
- 视觉 QA 用 Playwright 在 1440×1000、390×844 截图，程序断言：没有横向滚动、没有文字横向溢出、无控制台 error、灯箱可开/下一张/Esc 关闭；再人工看标题换行/孤字。用 `text-wrap:pretty`，中文标题用受控 `<br>`，不留下一个「话。」孤行。
- 文件命名一致：`01_hero_living`…`08_cutaway_plan`、`09_cutaway_iso`，PNG/JPG 同名。Contact sheet 在加图后要同步改 grid 和 VIEWS 数。
- 交付 README 写作口径：完整、可读、有边界；区分「可编辑源文件」「通用 GLB」「剖切 GLB」「概念级不是施工级」。
- 最后 `validate_deliverables.py` 检查必需文件，再检查目录没有可见临时文件、`.blend1`、`__pycache__`、误保存的 token。

## 常踩的坑（快速修复）

| 症状 | 原因 | 修复 |
|---|---|---|
| GLB 全白 / 灰 | 程序节点不被 glTF 解析 | 基础色回退 + `mat.diffuse_color`; round-trip 验证 |
| MCP 连接失败 | 用 `--factory-startup` 重启了 Blender | 正常启动，启用 addon，监听 9876 |
| 导出后 Blender 界面黑/不刷新 | 导出器切了 context/颜色 | 重开文件；saved workspace 记得写回 material preview |
| `KeyError`/TypeError 在某材质 | 材质名拼错或未在 `setup_materials` 注册 | 补材质，`reset_scene()` 全链重跑 |
| `OpenImageDenoise error: out of memory` | 1600×1200 降噪 OOM | `use_denoising=False`, 64 spp |
| 包裹位置错误 / `_link` 崩 | 场景 collection 不是当前 context | 用 `coll.objects.link(obj)` |
| 文字孤字 | 中文标题没有受控换行 | 手动 `<br>`；正文 `text-wrap:pretty` |
| Report 改了没变 | 只改模板，没有再 build | 重跑 `build_report.py` |
| Cesium 停在加载或 GLB 404 | 用 `file://` 开了页面 | 运行 `python -m http.server`，通过 `http://127.0.0.1:8787/` 访问 |
| 模型整体偏出锚点一个身位 | 用了未叠加节点变换的 accessor bounds，或两版 GLB 各自重算中心 | 用 `inspect_glb_geo.py` 算世界包围盒；双 GLB 共用同一 `modelMatrix` |
| 剖切／全彩切换墙体跳位 | 两模型中心不同／源文件原点或导出朝向不一致 | 锚点只取参考版（白沙用剖切版）的 placement，同矩阵切换 |
| 模型转 90°、南北反向或大小差一截 | Cesium 版本／forwardAxis 变化，或 Blender 根缩放没应用 | 用俯视截图与 `boundingSphere` 复验轴；回 Blender 查单位与根 scale，不在地图里临时乘数 |
| 模型浮空或埋进影像 | 把椭球高、地形高、展示 lift 混为一谈 | `liftMeters` 只做视觉偏移；用真实地形时重新采样地面高 |
| 测试时瓦片失败导致页面不 ready | 场景初始化被网络瓦片阻塞 | 本地 Cesium + 本地 GLB，先模型就绪；瓦片等待设超时 |

## 质量闸门

- [ ] 先证据后模型；面积、墙厚、门窗都已辨明「资料」或「推定」。
- [ ] 阶段脚本能从空场景重放；数字与命名语义化。
- [ ] 至少一张原始户型叠图、一轮灯光预览、最终 7–9 张渲染。
- [ ] 原 `.blend` + 原彩色 GLB + 剖切 GLB 都存在于最终目录。
- [ ] 两个 GLB round-trip 导入检查通过；没有误删灯/相机以外的重要资产。
- [ ] 报告已 rebuild，QA 通过，链接路径能相对打开。
- [ ] README、manifest、contact sheet 和报告中的数字同步。
- [ ] 做 Cesium 落位时：GLB 世界包围盒来自 `inspect_glb_geo.py`，模型矩阵无缩放，两版 GLB 共用矩阵与原点。
- [ ] 锚点、换算链、参照点和「概念落位 / 非测绘成果」写进页面与 README；没有控制点不宣称测绘精度。
- [ ] 本地 HTTP 可启动；桌面与移动端 QA 通过，三个视角、剖切／全彩、来源弹窗和默认动画实测通过。
- [ ] 用户私有素材 / PAT 没有进 repo；发布前用 `git status` 复核。

## 参考实现

- 本项目：`E:\github_star_project\ai_model_demo\baisha_jiaxu_sample`
  - `scripts\bs_common.py`、`s02_shell.py` … `s09_cutaway_preview.py`
  - `scripts\build_manifest.py`、`build_contact_sheet.py`、`build_report.py`、`preview_report.py`
  - `scripts\verify_glb_color.py`、`verify_cutaway_glb.py`
  - `README.md`、`analysis\render_manifest.json`、`analysis\cutaway_stats.json`
- 可运行地理落位实例（随仓库）：[examples/baisha_jiaxu_geo_demo](https://github.com/deliluo-long/blender-house-reconstruction/tree/main/examples/baisha_jiaxu_geo_demo)（Geo Fieldnote 001；本机源目录 `E:\ai_coding_projects\baisha_jiaxu_geo_demo`）
  - `app.js` 的 `buildModelMatrix()`、`computeView()`、`loadModel()`、`useModel()` 和 `qa_site.py`
  - 可复用实现：`references/scripts/cesium_geo_placement.js`、`inspect_glb_geo.py`、`qa_cesium_site.py`
  - 完整流程与样本：`references/cesium-glb-geolocation.md`、`references/sample-output/cesium_cutaway_placement.json`
- 参考项目说明与进一步坑位：`references\pipeline-notes.md`
