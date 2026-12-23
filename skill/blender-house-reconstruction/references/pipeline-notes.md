# Pipeline notes from the Baisha Jiaxu build

这些是从「白沙嘉序」样板间项目里提取的现场经验。适合作为复盘资料；不要把它们当通用定律。

## 一次真实项目的数据

- 概念：奶油原木 + 暖光 + 轻法式。原始资料标注 102–103㎡，有户型图、样板间视频、A/B 实景参考。
- 最终完整模型：1,446 个网格对象、25,737 顶点、22,959 多边形、85 个材质槽、17 盏灯、8 个机位；13 个集合。
- 渲染：8 张原始成片，尺寸以 1600×900 为主，轴向剖切为 1600×1200。成片 PNG/JPG 各一套，9 张拼成 2400×1960 的 contact sheet。
- 便携版本：原始彩色 GLB（约 11.2 MB，76 材质、7 贴图）；1.35m 剖切 GLB（7,080,712 bytes ≈ 6.8 MB，1,255 个网格、66 材质、4 贴图）。
- 剖切导出：删 216 件，修剪 71 件，保留 1,255 个网格；墙切到 ~2.065m 世界高度、保留通顶柜的 2.79m 高，这是设计而非 bug。
- 实际工时感受：搭建与修错占多数；最后报告大改也要重新 build 才能进单文件 HTML。

## 尺度与平面

本项目使用「像素→世界」单轴比例，约 `0.0126 m/px`（以实际房屋的测量参照为准）。把 `(70,1204)` 附近的左下角当作 `(0,0)`，y 向上翻转。

- 外墙高约 2.8 m，内墙可用 2.65 m；楼板厚 0.10–0.12 m。
- 天花板只影响俯视：出图前关掉 `Ceilings` 和 `Lighting` 的渲染可见性；导出 GLB 不要带灯与相机。
- 把床/柜摆进平面时，不要只看俯视图；门洞和过道宽要用模型 y 范围计算，摆放后从内部视角检查。
- 现实常见的错误：次卧衣柜放在门口直接堵门 20 cm。解决方式不是在渲染时隐藏，而是删除那组柜体并重出图。

## 代码细节、错误和修法

- 本机采用 DSH 的 `mcp-for-blender`（uvx 启动 + Blender addon 监听 9876）；`--factory-startup` 会导致 addon 缺失，所以交互式会话不要带。`read_factory_settings` 也不行。
- `bpy.ops.wm.read_factory_settings` 清场过一次导致 MCP 断线，后来恢复都是重新正常启动 Blender；脚本里只做 `bpy.data.objects.remove(do_unlink=True)` 清场。
- 通过 exec 执行帮助脚本时，要确保 `bpy` 是 `import bpy` 的同一模块；定义 `Z = ...` 时不能误拼 `KZ`。
- `collection.objects.link(obj)` 是放对象的正确路径；每次 add 到目标 collection，再设 smooth 或 bevel modifier 前确认 context 有效。
- 135 行 `_link` 如果引用不存在的集合名字会晚炸。集中注册材质（如 `ceramic_cream`、`book_sage`）后从 `s02` 开始按顺序重放；不要在残局上硬补对象。
- 几何 helper 的扩展：圆柱/盒子等用 `(cx,cy,cz)` 中心；举例 `box(name, loc, size, mat, bevel=0)` 宽是 x/y/z sequence。属具围绕桌面时，可以先算 tabletop_z 再看总高度。
- 在 `report_template.html` 的 CSS 中，`.spot-copy p { text-wrap: pretty; }` 能处理正文孤字；大标题要靠手动 `<br>` 决定三行位置。
- `build_report.py` 以 `data:image/jpeg;base64,...` 内嵌九张 JPG。报告生成器如果只改模板不重跑，index.html 还是旧的。检查 unresolved `{{...}}` token。
- `<img>` 的 lightbox 占位如果 `src` 为空会在 Playwright broken count 里显示 1；确认它有 `.lightbox-img` 等标记给 QA 过滤，而不是真的缺图。
- 本机 Pillow 在 `uv run --with pillow` 的一次声明里其实已缓存；可用 `C:\Users\91974\.local\bin\uv.exe run --python 3.13 --with pillow ...`。
- Playwright 验证环境同上，`--with playwright`。要固定用 headless Chromium；浏览器需要 `--allow-file-access-from-files` 或页面从 file:// 打开，内嵌图片都能加载。用 JS scroll 到 section 后再截图。

## GLB 颜色回退的具体路径

1. 处理前先备份原 `.blend`、GLB：本次备份 `baisha_jiaxu_model.blend.before_color_fix` 和 `baisha_jiaxu_model.before_color_fix.glb`；后续如果不需要就把备份移到 `analysis` 或忽略，不要留在最终区。
2. 遍历 `bpy.data.materials`：
   - `OUTPUT_MATERIAL` 或 `ShaderNodeBsdfPrincipled` 进 fallback；
   - 如果 `Base Color` 已 linked，向上采样链，找到 `RGB`/`TEX_IMAGE`/`MIX_RGB` 的可见常量；
   - 将这个值连到 `Base Color`（不要只在 socket.default_value 写数值，因为已有 link 的 default 无效）；
   - `mat.diffuse_color=(r,g,b,1)`。
3. `export_scene.gltf` 导出时 `use_selection=True` 并选中 MESH；如果只要选中的对象，要注意 `export_apply=True` 会处理 modifier。
4. 验证脚本不要只信反序列化 JSON；用真正的 `bpy.ops.import_scene.gltf(filepath=...)` 到空场景，再统计 objects/materials/images，并打印 baseColorFactor。PBR 材质有 `metallic/roughness`，也检查它们不是白/亮失控。
5. 带入噪点的 GLB 导入渲染可能比 Cycles 原渲染亮而平。此时要说明它只是几何与颜色回退预览，程序化外观看原 `.blend`。

## 剖切 GLB 脚本思路

- 先复制一份工作 `.blend`（如 `baisha_jiaxu_cutaway.blend`），只在这份里改。原工程不动。
- 选 `CUT_HEIGHT=1.35` 相对地面，而不是相对对象局部原点。
- 删除集合：Ceilings、Lighting、Artworks、Doors，以及名字里带 lobby_ / lift_ 的公区、窗帘（sheer/drape/curtain）、吊灯（chandelier）和 Decor 里的 mirror。入口门廊的墙是 Architecture，会随剖面一起被切，不单独删。
- 对每个 mesh 的 world-space `bound_box` 求 z bounds。参考脚本对 Architecture / Glazing 中 max_z 超过剖面的对象，按 `ratio=(CUT-z0)/(z1-z0)` 缩放对象 z，再在 view layer 更新后把最低点平移回原 z0。墙体从地面起算所以视觉上正确，但这是**对象缩放而非带封口的真剖切**，开放式顶部在合影里不明显；如果后续需要更严谨的交错视图，可改用 bmesh 裁切+封口。本次数据：墙切至 z≈2.065m（世界坐标）。
- 柜子/家具保留原高（即 2.79m 的那些 joinery），剖切只看墙体与门窗，不切家具。这样轴测能看到完整的柜体框架；太高的柜体可能挡住天花位置，但这是设计可接受的。
- 导出成单独 GLB，并在同目录写 `analysis/cutaway_stats.json`。统计包括 removed 原因、trimmed 数量、cut height、glb bytes、mesh count、material/texture count 和材质回退计数。
- 预览用独立脚本：加入 floor 与 plinth、不写回模型/GLB；相机正交 4:3、位置半径约 28、目标略高于地面。最终使用 64 spp、denoise off。24 spp 仅作快速看构图。

## 报告与 QA

- `report_template.html`（源模板）+ `build_report.py` → `index.html` 单文件；用 CWD 中 `renders` 的 JPG。加载九张。
- QA 视口：桌面 1440×1000、移动 390×844；判断页面 `scrollWidth == clientWidth`。
- 文本溢出检查：每个文本节点 range.getBoundingClientRect() 和最近的给宽容器比较；忽略 `.sr-only` 等。
- Lightbox 测试：点 slide 图 → 打开 → 检查 caption "01 / 09" → 点 next 到 "02 / 09" → Esc 关闭。注意空 img 不是 broken image。
- 最终截图：`analysis\report_desktop.png` (首屏)、`report_tour_living.png`、`report_tour_kitchen.png`、`report_tour_details.png`、`report_cutaway.png`、`report_mobile.png`。它们只是 QA/预览，不必全部放入最终交付目录，但放 `analysis` 可作凭据。
- 报告里的数值需在改图后同步：9 张图、11.2 MB 彩色 GLB、6.8 MB 剖切 GLB、`九次渲染`、图注编号 09/18。图片矩形比例（4:3）通过 `.cutaway-art .shot-frame{aspect-ratio:4/3}` 指定。

## GitHub 发布的注意事项

- 先 git init，`.gitignore` 排除 `.blend1`、`__pycache__`、`*.tmp`、`node_modules`、任何 token/凭据文件。
- 保留可复现资产：最终 PNG/JPG、index.html、README、脚本、GLB、.blend。大的中间前预览、视频素材与旧输出要决定是提交还是忽略；别盲目 `git add -A` 把 100MB 临时视频/26MB 预览提交。
- `github-push` skill 的约定：用 `gh` API 建仓（默认 private），再设 remote 推 master。若 HTTPS push 凭据不可用，按该 skill 的 gh-proxy 方式。
- 发布前用 `git status` 逐项看；不应有 token、cookies 或本机路径密钥。
