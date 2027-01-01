# R8 1.5.0 魔灯 · 中文精简卡包（stage2-zh）

基于 `R8_150_SD_CARD_minimal`（4 模块）的中文界面版。保留胶片架视觉与全部胶片/LUT 素材，只把显示文字换成中文，**内部菜单 key、配置、`.en`、模块引用全保持英文不变**。

## 变化

- `autoexec.bin` 365,504 B（XOR=0，footer `E12FFF13` 一致）
  - `src/rbf_font.c`：1 字节伪编码 CJK 渲染，28×28 黑体点阵内嵌 core
  - `src/menu.c`：`info->name` / `info->value` / `pickbox_string` / `print_help_line` 接入显示映射，未命中保留英文兜底
  - `src/ml_icons.h` + `src/menu_sidebar_r.c`：侧栏菜单行首 24px 单色图标（8 枚：胶片/滤镜/LUT/电量/白平衡/勾/沙漏/叉），tab 与顶栏标题中文；行文字统一右移 30px 留图标栏
- 4 个 `.mo` 全部用同一套 `R8_150.sym` 重编，95 个未定义符号缺失 0
- `fsgui.mo`：画幅比例 / 胶片模拟·工具 标题、底部操作提示与 2 个工具标签中文化；`looks.mo` 状态值（等待/失败/未应用）直接中文
- 85 组中文显示映射（151 字），覆盖顶层菜单、通用开关值、位置与 LUT 选项、4 模块菜单项及主要提示语

### 编码槽位（156 字上限）

| 槽位 | 字节 | 数量 |
|---|---|---|
| 1..127 | `0x81..0xFF` | 127 |
| 128 | `0x7F` | 1 |
| 129..136 | `0x01..0x08` | 8 |
| 137..138 | `0x0B..0x0C` | 2 |
| 139..156 | `0x0E..0x1F` | 18 |

`0x09/0x0A/0x0D` 保留给 `\t \n \r`，不得用作字形码。字节→槽位换算见 `src/ml_cjk_glyphs.h` 的 `ml_cjk_slot()`，生成器与预览脚本同一套规则。

## 与基线一致

- 模块：`batt_v` / `fsgui` / `looks` / `lvlut`（4 个）
- 胶片架视觉：`ML/FILM`、`ML/LOOKS`、`ML/LUT`、`ML/FONTS` 未动
- 内部设置键、`.en` 文件名、目录路径未动 → 可直接从 `R8_150_SD_CARD_minimal` 升级，设置不丢

## 已知边界

- 只翻高频层（85 条 / 151 字，占用 156 槽位中 151 个）；长句 `.help` 说明与低频技术项维持英文兜底
- 新增词条：改 `tools/zh_map.json` → 重跑 `tools/gen_i18n.py` → 重编 core + 模块 → `tools/preview_i18n.py` 校验
- `FAST` 宏（`optimize("-O3")`）与 `-Os` 混用时 GCC 会错误消除 CJK 绘制分支，故 `ml_cjk_draw_char` 固定 `noinline`，勿改回 `FAST`
- 字形码是单字节伪编码：任何按字节遍历/截断的代码都把它当一个字符处理，没问题；但不要对含中文的显示串做 `strlen` 当字符数用
- 真机字距/换行需实拍确认；出现显示异常可整目录换回 `R8_150_SD_CARD_minimal`

## 拷卡前先看卡

先按 `stage1-verified/docs/R8_魔灯安装必看_注意事项.md` §6 查卡（引导标记 / 持续写速 / 用途），**再看选哪个卡包**：本目录为 4 模块中文日常包，不含 `ogate` / `mlv_lite`；需要 Open Gate 24-30p 时，可在本包基础上补一个 `ogate.mo`（见 §6.3「中文 + OG 组合刷法」），或改用英文 `R8_150_SD_CARD_bootfix/`。RAW / MLV 保留给需要的人，模块 `mlv_lite.mo` 在 `bootfix` 包，卡合适即可用（要求见 §6.4）。OG 50/60p 档当前不可用，详见 §6.2。

## 拷卡

新卡可**全程在电脑上操作**：电脑格式化（exFAT 推荐 / FAT32）→ `stage1-verified/tools/patch_vbr.py <盘符> --write` 补引导 → 把本目录内容 robocopy 到卡根（先删原 `autoexec.bin` 与 `ML\`）→ `Write-VolumeCache -DriveLetter <卡盘符>` → 插相机开机。**不必先插相机格式化或先插一遍相机**；仅另一台新相机首次使用时需跑一次 `canon_bootflag4.py`。详见 `stage1-verified/docs/R8_魔灯安装必看_注意事项.md` §2。

## 回滚

`stage1-verified/R8_150_SD_CARD_bootfix`（7 模块原版）与 `stage1-verified/R8_150_SD_CARD_minimal`（4 模块英文版）均保留。

## v6 顶部标签栏 + 卡片列表（menu_style = 1，Sidebar 默认样式）
- tab 从左侧竖栏改为顶部一行（60px 高）：图标 + 中文名 + 选中项琥珀橙下划线；未选中灰色。
- 列表区域改为圆角卡片（x 18..702，y 80..412，8px 圆角 + 1px 描边），一屏 6 行。
- 选中行：浅一档灰底圆角块 + 左侧 3px 琥珀橙竖条；值保持琥珀橙，OFF/不可用为灰色。
- 面包屑行（y 54）：左侧 `胶片 > 胶片架`，右侧分页 `2/4` 与 `MENU 返回` 提示（仅子菜单内显示）。
- 只改 `src/menu_sidebar_r.c` 的坐标与绘制；Touch(2)/Canon(3)/Classic(0) 样式未动。
- 预览脚本 `tools/preview_v6.py` → `docs/ui_v6_preview.png`（近似渲染，仅供对照）。
- Light 配色（新增第 6 套，默认）：白底 #faf9f7、白卡片、浅灰选中行、琥珀橙 #c4882b；可在 设置 > Menu colours 里切回 Amber 等 5 套。

## v7 清理 CLog2 / 全量图标 / 点阵重绘 / 二选一条目面板
- 删除 CLog2：`模块 lvlut` 去掉 `CLog2 profile` 子菜单与 `ML/LUT/clog2.*` 三个文件（备份见仓库 `backup/removed_clog2_20261230/`）。
- 实时 3D LUT > 对数曲线：选项只剩 `CLog3 (look.lut)` 与 `Converted (cube.lut)`（max 0..1），`lut_file_path()` 1= cube.lut。
- 二选一条目（如 `Cubes written: Selected only / All 3`）不再单按即翻转，改为打开选项面板；仅 OFF/Off/None 开头或 IT_BOOL 才算开关（`menu.c: entry_is_bool`）。
- 中文字库改用 微软雅黑 Bold 25px、阈值 120 重绘 28x28 点阵，笔画连续不再断触（字表 153/156 未变）。
- 图标扩充到 19 枚：新增 curve/file/refresh/grain/button/gear/info/eye/chart/frame/dot；`mui_icon_for` 覆盖 Overlay/Movie/Film 下所有核心与模块条目，未知条目落到 dot，行首图标列不再空缺。
- 卡包 LUT 目录剩：8700V2.CUBE / IWLTBAP8700.CUBE / look.cube / look.lut。

## v8 修复 LUT 文件选项面板 / 顶部所有 tab 图标 / 竖向排版
- LUT 文件(.cube) 单击直接翻转的根因：menu_add 时 `entry_guess_icon_type` 在动态条目 min==max==0 时把它猜成 IT_BOOL 并固化。现在 `menu.c` 对带 update 的动态条目保留 IT_AUTO，`lvlut.c` 给该行显式 `.icon_type = IT_DICE`；SET 进入面板列出 ML/LUT 里所有 .cube。
- 顶部 tab 图标补全：Overlay 眼睛 / Movie Tweaks 齿轮 / Movie 立方 / Film 胶卷 / Audio 柱状 / Expo 太阳 / Prefs 齿轮 / Modules 滤镜 / Scripts 文档 / VRAM 柱状 / Help 信息 / Debug 齿轮，未知 tab 兜底圆点；超过 7 个 tab 自动窗口滚动（左右三角提示）。
- 排版：面包屑 y=51（28px 字底 79，卡片上沿 82 不再压字）；卡片 y=82..414；行起点 86，6 行到 410；底栏分隔线 418，两行帮助 420/450..478，第二行不再被屏幕底截断。
- 中文映射：删除已移除的 CLog2 四条旧翻译腾出字位，新增 Help 帮助 / Modules 模块 / Scripts 脚本 / VRAM 显存；字库 155/156。

## v11 ROM0 读取探测项（2027-01-01）
- `src/debug.c` 新增 `Dump ROM0 head (8MB)`：在 Debug 菜单中，按 32×256 KiB 堆缓冲分段读 `0xE0000000` 起 8MB，写 `ML/LOGS/ROM0_HEAD.BIN`；屏幕显示 `ROM0 head: i/32` 与 `ROM0 head done`。
- 用途：在跑全量 `Dump ROM and RAM`（64MB ROM0 + 64MB ROM1 + 256MB RAM4 = 384MB）前，先验证 DIGIC X 上 ROM0 可被 memcpy 读出并写卡，降低死机风险。
- 未改动原有 `Dump ROM and RAM` 任务、4 个模块与拍摄逻辑。

## v11b 修复信息条 SYM_* 符号变 '?'（UTF-8 回归）
- 根因：v9 改 UTF-8 后 `ml_utf8_next()` 把非合法 UTF-8 起始字节（0x80..0xBF）一律返回 '?'，导致 `src/bmp.h` 的单字节 `SYM_*` 符号全坏：`SYM_ISO`(0x80)、`SYM_F_SLASH`(0x81)→`?5.6`、`SYM_1_SLASH`(0x82)→`?1/xxx`、`SYM_DEGREE`(0x83)、`SYM_PLUSMINUS`(0x85) 等。
- 修复：`ml_utf8_next()` 对非 UTF-8 起始字节返回原字节（保留单字节符号直通），合法 UTF-8 多字节解码不变；不改任何中文映射或菜单布局。
