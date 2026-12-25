# 把住宅 GLB 放回街区：CesiumJS 地理落位与交互预览

把已经导出的住宅 GLB 按 **1 个单位 = 1 米**放进 WGS 84 地球，用卫星影像查看周边关系，并支持街区／地块／俯瞰视角、剖切／全彩切换和来源说明。仓库内可运行实例：[examples/baisha_jiaxu_geo_demo](https://github.com/deliluo-long/blender-house-reconstruction/tree/main/examples/baisha_jiaxu_geo_demo)（Geo Fieldnote 001）。

> **边界先说清**：这条流程解决的是「按米制建模 → 1:1 放入地理坐标 → 与底图同尺度显示」。它不证明重建尺寸等于实测尺寸，也不把公开网页坐标升级为测绘成果。落位必须标成「概念落位 / 非测绘成果」。

## 1. 先审计模型，不要凭文件名猜尺寸

glTF 2.0 规定长度单位为米，但前提是 Blender 建模与导出保留了米制比例。先确认：

- 模型是按真实米制尺寸搭建的，还是仅为视觉比例；若是后者，交付必须写「比例假设」。
- 不要把 `accessor.min/max` 直接相加当整栋房子的外轮廓。GLB 的每个网格节点可能带 `translation`、`rotation`、`scale`，要先叠加节点变换。白沙剖切模型有 453 个非单位缩放的节点；忽略节点变换会把外轮廓算错。
- 同一项目的完整彩模和剖切模要核对原点、朝向与相对尺度。它们通常共用世界原点，但包围盒不同；剖切版外侧少掉的部件或彩模多出的陈设都会改变包围盒，不能各用各的中心直接压到锚点上。

审计命令：

```powershell
python references/scripts/inspect_glb_geo.py house_cutaway.glb `
  --yaw-degrees -90 --lift-meters 0.25 `
  --json-out analysis/cesium_cutaway_placement.json
```

以白沙剖切 GLB 为例，审计结果见 [sample-output/cesium_cutaway_placement.json](sample-output/cesium_cutaway_placement.json)：

| 项目 | 结果 |
|---|---:|
| glTF 节点 / 网格节点 | 1,255 / 1,255 |
| 世界包围盒尺寸 X×Y×Z | 11.12 × 2.976 × 10.24 m |
| 默认 `yaw=-90°` 后的东西向 / 南北向 / 高 | 11.12 / 10.24 / 2.976 m |
| `centerEastMeters` / `centerNorthMeters` | 5.55 / 5.11 |
| `liftMeters` | 0.25（展示偏移，不是实测高程） |

脚本里的 `units.gltfLengthUnit = metre` 是单位约定，不是对实物的测量证明。README 和页面仍应写「尺寸来自重建模型的包围盒，不是实测户型」。

## 2. 定 WGS 84 锚点，并保留证据链

1. 优先获取地块／建筑的 WGS 84 经纬度。只有 BD-09 或 GCJ-02 时，明确写出原始坐标、假设的来源坐标系和转换链，例如 `BD-09 → GCJ-02 → WGS 84`。转换结果只是推算值，坐标精度不应超过原始资料。
2. 记录发布页／地图 URL、检索日期和字段含义。白沙例子从房天下公开页的 `Place.geo` 字段取坐标，按 BD-09 处理并换算。
3. 用一个稍远的、可独立检索的地图参照点做量级检查。白沙例子使用约 112 m 外的「区委党校」检索点画虚线与距离标签。它是**方位／量级校验**，不是控制点测量。
4. 在页面左侧、来源弹窗和 README 三处重复：锚点来源、换算链、参照距离、非测绘声明。不要把 6 位小数显示成「厘米级精度」。
5. 若用户提供了正式宗地红线、控制点或实测坐标，应以正式资料为准并重新校核；不要在概念落位结果上继续叠加伪精确的小数位。

## 3. 从 GLB 包围盒到 ENU 模型矩阵

### 3.1 坐标系

- `Cesium.Cartesian3.fromDegrees(lon, lat, 0)` 使用 WGS 84 椭球，高度 0 指椭球面，不是海拔或影像地面高程。
- `Cesium.Transforms.eastNorthUpToFixedFrame(...)` 在锚点建局部 ENU 坐标系：`+X` 东、`+Y` 北、`+Z` 天，单位米，随地球曲率固定在地球上。
- 本模板用 `Cesium.EllipsoidTerrainProvider`，模型落在椭球面；若改用真实地形，要另做地形采样并把地面高度纳入落位，不能假定「高程 0」仍是地面。

### 3.2 轴向对应

在 CesiumJS 1.148.1、默认 glTF 朝向（`up=+Y, forward=+Z`）和 Blender 默认的 Y-up 导出下，实测有效轴校正为：

```text
glTF (x, y, z) --Cesium 轴校正--> 旋转前局部 (east=z, north=x, up=y)
               --绕天轴 yaw=-90°--> 最终局部 (east=x, north=-z, up=y)
```

因此对 `yaw=-90°`：

```text
centerEastMeters  = (minX + maxX) / 2
centerNorthMeters = -(minZ + maxZ) / 2
```

`inspect_glb_geo.py` 会按传入的任意 `--yaw-degrees` 统一计算这两个中心值，不需要手工交换轴。若升级 Cesium、改 `forwardAxis`、或在 Blender 里整体旋转了根节点，必须用俯视截图和模型 `boundingSphere` 重新确认轴向，不能把 `-90°` 当永恒常数。

模型矩阵不含缩放：

```text
M_world = M_ENU(anchor)
        × T(-centerEastMeters, -centerNorthMeters, +liftMeters)
        × Rz(yawDegrees)
```

`centerEastMeters` / `centerNorthMeters` 是旋转后、平移前的最终 ENU 中心；`liftMeters` 是避免与地面线打架的展示抬升，不代表实测室内地坪标高。`M_ENU` 与平移用米，GLB 顶点用米，所以没有额外的 `scale`。

### 3.3 模板代码

`references/scripts/cesium_geo_placement.js` 可直接与页面一起加载，暴露 `window.CesiumGeoPlacement`：

```javascript
const site = CesiumGeoPlacement.createSite(Cesium, {
  lat: 30.48007717485435,
  lon: 114.27246168148342,
  heightMeters: 0
});

// 数值由 inspect_glb_geo.py 的输出给出；不要凭感觉调。
const placement = {
  centerEastMeters: 5.55,
  centerNorthMeters: 5.11,
  liftMeters: 0.25,
  yawDegrees: -90
};
const modelMatrix = CesiumGeoPlacement.buildModelMatrix(Cesium, site, placement);

const cutaway = await CesiumGeoPlacement.loadModel(Cesium, viewer, {
  url: 'assets/models/baisha_jiaxu_cutaway.glb',
  modelMatrix,
  show: true,
  credit: 'Show-flat reconstruction · project archive'
});

// 两个 GLB 共用同一个 matrix；不要第二个模型重新算一套中心。
const full = await CesiumGeoPlacement.loadModel(Cesium, viewer, {
  url: 'assets/models/baisha_jiaxu_model.glb',
  modelMatrix,
  show: false,
  credit: 'Show-flat reconstruction · project archive'
});

const models = { cutaway, full };
CesiumGeoPlacement.showOnly(models, 'cutaway'); // 切模只改 show，不重复加载
```

要点：

- 将 `placement` 的四个数作为项目配置写进 `app.js`，并附上来源／脚本命令，避免散落魔法数。
- 两个 GLB 必须共用同一矩阵。白沙完整彩模的自身包围盒比剖切版南北向更长；实际页面仍以剖切版外轮廓的中心作为共同锚点，保证切换时墙体不动。
- `Cesium.Model.fromGltfAsync` 不传 `scale`。需要改变真实比例应先回到建模／导出阶段改米制尺寸，不应只在地图里乘一个数。
- `modelMatrix` 用 `Cesium.Matrix4.clone` 传给每个模型，避免多个 `Model` 共享可变矩阵引用。

## 4. 页面骨架与离线边界

最小静态项目：

```text
house_geo_demo/
├─ index.html
├─ app.js
├─ cesium_geo_placement.js
├─ styles.css
├─ serve.cmd
├─ assets/models/*.glb
└─ vendor/cesium/            # CesiumJS 的 Build/Cesium 内容，本地化
```

`index.html` 里先设 `CESIUM_BASE_URL`，再加载 Cesium 与模板：

```html
<link rel="stylesheet" href="vendor/cesium/Widgets/widgets.css">
<script>window.CESIUM_BASE_URL = './vendor/cesium/';</script>
<script defer src="vendor/cesium/Cesium.js"></script>
<script defer src="cesium_geo_placement.js"></script>
<script defer src="app.js"></script>
<div id="cesiumContainer"></div>
```

启动必须是 HTTP，不是 `file://`：

```powershell
python -m http.server 8787 --bind 127.0.0.1
```

这只是本地静态文件服务，不是后端，也没有 API／数据库。`file://` 下浏览器会拦截 GLB 与 Cesium 资源；`app.js` 里可对 `location.protocol === 'file:'` 给出明确错误提示。

建议 Viewer：

- `baseLayer: false`，自行加影像层以便设置署名与离线策略；
- `terrainProvider: new Cesium.EllipsoidTerrainProvider()`，与椭球面落位假设一致；
- 本地打包 `Cesium.js`、Widgets、Workers、Assets，不依赖 CDN；
- 影像层使用获授权的底图，保留 Esri/数据提供方署名。联网加载影像时，用户等待应以「模型就绪」为主，瓦片加载最多再等 ~5.5 秒，断网时地球与模型仍能显示，不要让影像失败拖死整个场景；
- 对外披露底图是第三方在线栅格，页面不缓存／重分发原始瓦片。

## 5. 相机预设与切换

模板的 `computeCameraView(Cesium, site, preset)` 用米和角度描述镜头：

```javascript
const views = {
  overview: { distanceMeters: 610,  headingDegrees: 28, pitchDegrees: -51,   targetHeightMeters: 2.0 },
  site:     { distanceMeters: 24.5, headingDegrees: 32, pitchDegrees: -31,   targetHeightMeters: 0.85 },
  top:      { distanceMeters: 24,   headingDegrees: 0,  pitchDegrees: -89.6, targetHeightMeters: 0.45 }
};
const cameraView = CesiumGeoPlacement.computeCameraView(Cesium, site, views.site);
viewer.camera.setView(cameraView);
```

- `headingDegrees` 从正北顺时针；`pitchDegrees=-90` 是垂直向下；`distanceMeters` 是相机到局部目标点的米制距离。
- 用 `Matrix4.getMatrix3(siteEnu)` 把局部方向转到 ECEF，`destination = target - direction * distance`。这样切换视角时不会受世界坐标轴方向影响。
- 默认入口可先在街区全景，模型就绪后 `setTimeout(..., 1150)` 自动飞向地块；用 `?view=site&model=cutaway` 这类查询参数可关闭自动动画并复现深链。
- 移动端可给 site 视角更大的距离（例子中从 24.5 m 调到 30 m），但模型矩阵不变。
- 视口较近时设置合理的最小缩放距离，避免相机钻进模型。
- 给辅助功能留控制：`aria-pressed` 反映当前模型／视角，加载区 `role=status`，`prefers-reduced-motion` 跳过飞行动画。

## 6. 来源说明与画面信息

建议固定显示以下内容，而不是只放 README：

- 锚点的 WGS 84 经、纬度及「概念落位 / 非测绘成果」；
- 「剖切」与「全彩」标签、当前比例「1:1（建模尺度）」；
- 地块外轮廓虚线、指北／比例尺或相机米制读数；
- 「查看落位依据」弹层：资料 URL、坐标系与换算链、模型尺寸来源、参照点距离、底图署名、局限与补件清单。

页面里的比例尺与相机测距是 Cesium 场景内的显示工具，不能作为测绘仪器读数宣传。

## 7. 自动化验收

模板提供通用 Playwright 脚本 [scripts/qa_cesium_site.py](scripts/qa_cesium_site.py)。约定页面暴露 `window.__GEO__`（`state.readyFlag`、`state.currentView`、`state.currentModel`、`setView`、`setModel`、`getCameraInfo`），并使用 `.view-tabs [data-view]` 与 `.model-tabs [data-model]` 按钮。

```powershell
uv run --python 3.13 --with playwright python references/scripts/qa_cesium_site.py `
  --base-url http://127.0.0.1:8787/ `
  --check-auto-dive
```

脚本检查：

- 首页 HTTP 200，模型加载就绪；
- 1440×900 与 390×844 下无横向溢出；
- 街区／地块／俯瞰三个按钮切换后状态生效；
- `剖切 ↔ 全彩` 只显示当前模型；
- 来源弹窗能打开／关闭（若存在 `#open-method`）；
- 无参数默认链接会自动飞到地块（加 `--check-auto-dive` 时）；
- 控制台 error 与页面异常为 0。

保存 `docs/qa_report.json` 与 7 张桌面／移动截图后再人工看图：模型外轮廓应被虚线框包住，剖切／全彩切换时墙体不能跳位，移动端地图高度与堆叠顺序正确。

还可以在运行时核对落位：用 `inverseTransformation(siteEnu)` 乘 `model.boundingSphere.center`，转换到局部 ENU 后，`east` 与 `north` 应接近 0，`up` 应约等于「GLB 的 Y 中心 + liftMeters」。白沙剖切版得到的中心约为 `(0, 0, 1.553) m`，与 `1.303 + 0.25` 相符（`boundingSphere` 是紧包围球近似，适合查轴向／落位，不应当作测量边界）。

## 8. 白沙例子的验收结果

- WGS 84 锚点：`30.480077°N, 114.272462°E`（由发布页 BD-09 字段推换算，约 112 m 党校检索点作量级校验）。
- 1:1 落位：剖切模型外轮廓 `11.12 × 10.24 m`，双 GLB 共用 `centerEastMeters=5.55`、`centerNorthMeters=5.11`、`liftMeters=0.25`、`yawDegrees=-90`。
- 浏览器验收：1440×900 桌面与 390×844 移动均无横向溢出；视角、模型、来源弹窗和默认自动飞行动画通过；控制台错误 0 条。
- 已知边界：锚点由公开字段换算，没有控制点；外轮廓来自概念重建，不是实测户型；这份 demo 只承诺概念级地理展示，不用于导航、报建、权属或施工放样。

## 9. 常见故障

| 症状 | 可能原因 | 修复 |
|---|---|---|
| 页面停在加载或 GLB 404 | 用 `file://` 打开了页面 | 用 `python -m http.server` 走 HTTP |
| 模型偏到锚点外一个身位 | 用了未加节点变换的 accessor bounds，或中心值取错版本的所有 GLB | 跑 `inspect_glb_geo.py`；两版共用同一 `modelMatrix` |
| 剖切／全彩切换时墙体跳位 | 两模型各自重算中心，或原点／导出朝向不一致 | 冻结同一个矩阵；重新导出时统一根节点 |
| 模型转了 90° 或北向反了 | Cesium 版本／forwardAxis／Blender 根旋转变化 | 用俯视图与 `boundingSphere` 查轴，改 `yawDegrees`，不要只凭感觉试 |
| 模型比底图大／小一截 | 建模单位、导出缩放或场景 scale 改变了 | 回 Blender 核对 `unit_settings`、父级／根对象 scale，再审计 GLB 世界包围盒 |
| 修改模型后比例尺不对 | 新导出的 GLB 未更新 placement | 重跑审计并更新项目配置与 README 数字 |
| 模型浮空或沉入地面 | 混淆椭球高、地面高程、展示 lift | 只用 `liftMeters` 做视觉微调；如用真实 terrain，单独采样地面高 |
| 断网时一直转圈 | 等待远程影像瓦片没有超时 | 本地 Cesium + 本地 GLB；瓦片等待设超时并让模型先就绪 |
| 手机页面横向滚动 | Cesium canvas 默认宽度或侧栏未约束 | 给地图容器 `min-width:0`、`width:100%`，做 390×844 溢出回归 |
