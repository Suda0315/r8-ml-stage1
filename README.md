# Canon EOS R8（固件 1.5.0）魔灯 · 中文精简版 + 引导安装包

归档时间：2026-12-30（2027-01-01 补安装引导说明）

## 🔴 装之前必读

**不是「拷卡包就能开机」**：R8 启动魔灯需要两个引导标记同时存在 —— ① 机身 `EnableBootDisk`（相机侧，一次性，`tools/canon_bootflag4.py`）② SD 卡 VBR 标记（`EOS_DEVELOP` + `BOOTDISK`，`tools/patch_vbr.py`）。缺一个，相机就像没装一样正常开机。

**完整安装步骤、排查表、卸载回退、卡包选择**见 👉 [`stage1-verified/docs/R8_魔灯安装必看_注意事项.md`](stage1-verified/docs/R8_魔灯安装必看_注意事项.md)

## 现状

- 上游：`DangLamTung/magic-lantern-r8_build150`，分支 `r8-boot-crash`，commit `df91ac2`
- Err70 已修（自有栈 `task_create_own_stack`），真机开机可用
- 已验证卡包：`stage1-verified/R8_150_SD_CARD_bootfix/`
  - `autoexec.bin` 301,952 B（XOR == 0，footer `E12FFF13`）
  - `ML/MODULES/` 32 个 `.mo`，`ML/SETTINGS/` 7 个 `.en`：`audiose batt_v fsgui looks lvlut mlv_lite ogate`
  - `ML/FILM/` 3 个 83,036B 成品：`LUNA_IN1`(4800K)、`LUNA_BK1`(5200K)、`KODAK250D`(不改 WB)
  - `ML/LUT/` 3 个 cube：`look.cube`(C170 默认)、`IWLTBAP8700.CUBE`、`8700V2.CUBE`
- 本地改造：`modules/lvlut/lvlut.c`（+158/−4 行，Change-001），新增 `ML/LUT/*.cube` 文件选择器，真机已确认可用

## 目录

| 路径 | 说明 |
|---|---|
| `stage1-verified/docs/R8_魔灯安装必看_注意事项.md` | **先读这个**：引导前提、安装步骤、排查表、卸载回退 |
| `stage1-verified/R8_150_SD_CARD_zh/` | 中文版卡包（推荐）：4 模块 + Dark 主题 + Spotmeter/False color |
| `stage1-verified/R8_150_SD_CARD_minimal/` | 英文 4 模块卡包（中文版异常时回退） |
| `stage1-verified/R8_150_SD_CARD_bootfix/` | 英文 7 模块卡包（含 ogate / audiose / mlv_lite，完整功能基线） |
| `stage1-verified/R8_150_SD_CARD_initial_20261229/` | 12-29 初版卡包（归档对照） |
| `stage1-verified/docs/` | 交接文档、安装步骤、胶片使用说明、工作日志 |
| `stage1-verified/tools/` | `patch_vbr.py`（卡侧引导）、`canon_bootflag4.py`（机身侧引导）、XMP 转换、LUNA 预设 |
| `magic-lantern-r8_build150/` | 完整源码（含上游 git 历史 + 本地 `lvlut.c` 改动） |
| `qemu-canon-r8-docs/` | 配套仓库的分析文档、脚本、工具（不含 QEMU 源码） |

## 硬禁区

- 不得建 `.en` 的模块：`crop_rec`、`edmac`、`mlv_snd`、`selftest`、`yolo`、`adtglog2`、`edmaclog`、`raw_twk`
- `ogate` 与 `xpan_mmu` 互斥；`Open Gate` 与 `XPan`/`RAW` 不兼容
- 卡根不得留 `EOSR8150.FIR`
- 本地编的 core 必须与自己编的 `.mo` 配套，不能混用作者预编译版本
- `ML/FILM` 至少留一个 83,036B `.BIN`，`looks` 首次转换 XMP 要借其色调块

## 已知遗留

- 偶发崩溃：`ASSERT nullptr at Prima::SensorDriverState.c:2841` / `ImgScheStateShootNormal.c:1350`，属作者 issue #50 第二类，尚未定位
- 原生 C-Log2 拍摄、`.pf2`、`.pf3` 离线转 83k：均不可用/未做
- RAW/CRX/CRM 无声音；`.CRM` 需作者 MLV App fork

## Stage 2 · 精简版（已完成）

- 卡包：`stage1-verified/R8_150_SD_CARD_minimal/`
- 功能减法：7 模块 → 4 模块（`batt_v`、`fsgui`、`looks`、`lvlut`）；删 `ogate`（拍不了 Open Gate）、`audiose`、`mlv_lite` 及其余 25 个未启用 `.mo`
- 核心 `autoexec.bin`、胶片架视觉、`ML/FILM`、`ML/LOOKS`、`ML/LUT` 全部未动；校验通过（95 个符号全部可解析、XOR=0、magic `E12FFF13`）
- 中文对照卡：`stage1-verified/docs/R8_150_精简版_中文对照卡.md`
- 回滚：`stage1-verified/R8_150_SD_CARD_bootfix/` 为完整 7 模块基线

## Stage 2 · 中文菜单版（已完成，待真机验证）

- 卡包：`stage1-verified/R8_150_SD_CARD_zh/`
- `autoexec.bin` 323,584 B（XOR=0，footer `E12FFF13`）；core + 4 个 `.mo` 全套重编，95 个符号缺失 0
- 实现：1 字节伪编码 CJK 点阵（156 槽位，28×28 黑体），显示层映射、内部 key 全不动；85 组中文文案 / 151 字
- 槽位方案：`0x81..0xFF`(127) + `0x7F`(1) + `0x01..0x08`(8) + `0x0B..0x0C`(2) + `0x0E..0x1F`(18)；`0x09/0x0A/0x0D` 保留
- 接入点：`menu.c` 的 `name/value/pickbox_string/print_help_line`；`looks.mo` 的等待/失败/未应用直接中文字面量
- 生成链：`tools/zh_map.json` → `tools/gen_i18n.py` → `src/ml_cjk_glyphs.h` / `ml_i18n_str.h` / `ml_i18n_lookup.h`
- 字体预览：`docs/i18n_preview.bmp`（用编译产物真实字形渲染）
- 校验脚本：`tools/preview_i18n.py`（85/85 中文字符串命中二进制）
- 已知坑：`FAST` 宏（`optimize("-O3")`）与 `-Os` 混用会让 GCC 错误消除 CJK 绘制，`ml_cjk_draw_char` 必须 `noinline`

> 注：源码目录内 `origin` 仍指向上游 `DangLamTung/...`，是本仓库的子目录而非本仓库 remote；归档时勿误推上游。
