# R8 1.5.0 魔灯 · 中文精简卡包（stage2-zh）

基于 `R8_150_SD_CARD_minimal`（4 模块）的中文界面版。保留胶片架视觉与全部胶片/LUT 素材，只把显示文字换成中文，**内部菜单 key、配置、`.en`、模块引用全保持英文不变**。

## 变化

- `autoexec.bin` 319,232 B（XOR=0，footer `E12FFF13` 一致）
  - `src/rbf_font.c`：新增 1 字节伪编码 CJK 渲染（0x81..0xFB，28×28 黑体点阵，内嵌 14,336 B）
  - `src/menu.c`：`info->name` / `info->value` / `pickbox_string` 接入显示映射，未命中保留英文兜底
- 4 个 `.mo` 全部用同一套 `R8_150.sym` 重编，95 个未定义符号缺失 0
- `fsgui.mo`：画幅比例 / 胶片模拟·工具 标题、底部操作提示与 2 个工具标签中文化
- 69 组中文显示映射，覆盖顶层菜单、通用开关值与 4 模块高频菜单项

## 与基线一致

- 模块：`batt_v` / `fsgui` / `looks` / `lvlut`（4 个）
- 胶片架视觉：`ML/FILM`、`ML/LOOKS`、`ML/LUT`、`ML/FONTS` 未动
- 内部设置键、`.en` 文件名、目录路径未动 → 可直接从 `R8_150_SD_CARD_minimal` 升级，设置不丢

## 已知边界

- 只翻高频层（69 条）；其余低频/技术项维持英文兜底，避免 673 条全翻带来的字库膨胀与布局风险
- 中文只占 0x81..0xFB 共 123 个槽位（剩余 4 槽）；新增词需重跑 `tools/gen_i18n.py`
- `FAST` 宏（`optimize("-O3")`）与 `-Os` 混用时 GCC 会错误消除 CJK 绘制分支，故 `ml_cjk_draw_char` 固定 `noinline`，勿改回 `FAST`
- 真机字距/换行需实拍确认；出现显示异常可整目录换回 `R8_150_SD_CARD_minimal`

## 拷卡

把本目录内容 robocopy 到卡根（先删原 `autoexec.bin` 与 `ML\`），然后 `Write-VolumeCache -DriveLetter <卡盘符>`。

## 回滚

`stage1-verified/R8_150_SD_CARD_bootfix`（7 模块原版）与 `stage1-verified/R8_150_SD_CARD_minimal`（4 模块英文版）均保留。
