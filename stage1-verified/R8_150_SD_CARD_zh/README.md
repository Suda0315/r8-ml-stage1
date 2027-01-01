# R8 1.5.0 魔灯 · 中文卡包（stage2-zh，v13）

中文白色 UI + 19 图标 + 胶片架视觉；**内部菜单 key、配置、`.en`、模块引用全保持英文不变**。

## 当前构成（v13）

- `autoexec.bin` 369,344 B（MD5 `5A6B1246…`，XOR=0，footer `E12FFF13`）；同版 `ML/MODULES/R8_150.sym`（MD5 `F02B9A65…`）
- 中文 UTF-8 直存（`src/rbf_font.c`），28×28 点阵按 Unicode 码点查表，**无 156 槽上限**；`tools/zh_map.json` → `tools/gen_i18n.py` 生成
- 6 模块全部按同一套 `R8_150.sym` 重编，未定义符号缺失 0：
  - 基础 4：`batt_v` `fsgui` `looks` `lvlut`
  - 可选 2：`ogate`（Open Gate 24-30p，50/60p 不可用）、`mlv_lite`（RAW/MLV，需快卡实测）
  - 每个模块都有对应 `ML/SETTINGS/<name>.en` 启用标记；缺 `.en` 时 `MODULES.LOG` 会显示 `loaded=4 count=5`
- v12 新功能：带子选项条目 SET 进面板（波形图/直方图）、快门角（OFF/45/90/180/270/360°）、恢复 `Log curve = CLog2 approx (clog2.lut)`（仅近似重编码，不增加宽容度）

## 已知边界

- Open Gate **仅 24-30p**：电影 LiveView 改模式后按一次 Canon MENU 退出 LiveView 才应用补丁；50/60p 会触发 CRASH00-04 传感器时序断言，与卡速无关
- CLog2 近似：`Log curve` 选 CLog2 后还需显式按 `Apply selected .lut` 才生效（防误触）；它只做 CLog3→CLog2 曲线重编码，不恢复已 clip 高光。真 CLog2 宽容度需录 RAW 后期 `linear_to_clog2.cube`
- RAW/MLV：不承诺稳定，按目标档位与卡实测；exFAT 强烈建议（FAT32 4GB 截断）
- 新增中文词条：改 `tools/zh_map.json` → 重跑 `tools/gen_i18n.py` → 重编 core + 全部模块 → 同步 `R8_150.sym`
- `FAST` 宏与 `-Os` 混用时 GCC 会错误消除 CJK 绘制分支，`ml_cjk_draw_char` 固定 `noinline`，勿改回 `FAST`

## 拷卡前先看卡

先按 `stage1-verified/docs/R8_魔灯安装必看_注意事项.md` §6 查卡（引导标记 / 持续写速 / 用途），再决定开哪些模块：本包已带 `ogate.mo` 与 `mlv_lite.mo`（及各自 `.en`），不需要额外补件；若只想用基础 4 模块，删掉这两个 `.mo` 和对应 `.en` 即可。OG 50/60p 档当前不可用，详见 §6.2；RAW 卡要求见 §6.4。

## 拷卡

新卡可**全程在电脑上操作**：电脑格式化（exFAT 推荐 / FAT32）→ `stage1-verified/tools/patch_vbr.py <盘符> --write` 补引导 → 把本目录内容拷到卡根 → `Write-VolumeCache -DriveLetter <卡盘符>` → 插相机开机。**不必先插相机格式化或先插一遍相机**；仅另一台新相机首次使用时需跑一次 `canon_bootflag4.py`。详见 `stage1-verified/docs/R8_魔灯安装必看_注意事项.md` §2。

⚠️ **给已用过的卡升级时不要覆盖 `ML\SETTINGS\magic.cfg` 与 `MENUS.CFG`**（相机保存的个人配色/叠加/菜单设置）；只覆盖 `autoexec.bin`、`ML\MODULES\`（含 `R8_150.sym` 与 `.mo`/`.en`）、`ML\LUT\` 和 `README.md`。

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

## v12（2027-01-01）：子选项面板 / 快门角 / CLog2 近似 / RAW 模块
- `src/menu.c` SET 分支：带 children 的条目优先进子选项面板（不再翻转父开关）；`src/zebra.c` 给波形图/直方图子面板补 `ON/OFF` 行，面板内可开关也可调尺寸/类型。
- `src/movtweaks.c` 新增 `Shutter Angle`（OFF/45/90/180/270/360°）：按 `角度/(360*fps)` 换算并调用 `lens_set_rawshutter()`；与 `Shutter Lock` 互斥；帧率变化或机身改动快门时自动重算，录制中不写。
- `modules/lvlut/lvlut.c` 恢复 `Log curve = CLog2 approx (clog2.lut)`（index 1，0=look.lut，2=cube.lut），卡包补回 `clog2.lut/.prof/_tone.bin`；保留需显式 `Apply selected .lut` 的防误触设计。
- 卡包补 `ogate.mo/.en` 与 `mlv_lite.mo/.en`，全部 6 模块用新 sym 重编；中文映射新增快门角、快门角帮助、CLog2 近似说明、波形/直方图 ON/OFF 等。

## v13（2027-01-01）：修复信息条光圈/快门冻结与数值错误
- 根因：R8 关闭 `FEATURE_EXPO_OVERRIDE`，但电影 LiveView 手动曝光下 `CONTROL_BV` 仍非 0。`src/lens.c` 中 `PROP_APERTURE`、`PROP_APERTURE_AUTO`、`PROP_SHUTTER_AUTO` 都被 `if (!CONTROL_BV)` 挡住；`PROP_SHUTTER` 的 read-only fallback 又排除了 Av/P。于是只有走 `PROP_LENS_DYNAMIC_DATA` 的焦段会变，光圈/快门冻结在开机值；电影模式快门经 APEX fallback 反算，数值也不对。
- 修复：`#ifndef FEATURE_EXPO_OVERRIDE` 下四路属性全部 read-only 直更 `lens_info`（`if (raw)` 防 0 抹除），`FEATURE_EXPO_OVERRIDE` 分支原样保留；`src/debug.c` 新增 `Expo props (BV/Sh/Ap/FL)` 只读诊断项，显示 `CONTROL_BV` 与 raw 快门/光圈/焦段/ISO。
- 同版新 `R8_150.sym`，6 模块全部按新 sym 重编，符号依赖缺失 0；中文映射新增诊断项名称。
