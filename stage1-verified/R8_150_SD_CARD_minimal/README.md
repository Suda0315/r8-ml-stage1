# R8 1.5.0 魔灯 · 精简版卡包

基于 `R8_150_SD_CARD_bootfix`（stage1-verified）做功能减法，**核心、胶片架、LUT 视觉全部未动**。

## 改动

| 项 | 原版 | 精简版 |
|---|---|---|
| 启用模块 `.en` | 7 | 4：`batt_v`、`fsgui`、`looks`、`lvlut` |
| 模块文件 `.mo` | 32 | 4（同上）+ `R8_150.sym` |
| 停用 | — | `ogate`（拍不了 Open Gate）、`audiose`（音效替换）、`mlv_lite`（RAW/MLV）及其余 25 个未启用模块 |
| `autoexec.bin` | 301,952 B | **完全一致**（XOR=0，magic `E12FFF13`） |
| `ML/FILM`、`ML/LOOKS`、`ML/LUT`、`ML/FONTS` | 原样 | **原样** |

## 校验

- 4 个保留模块的 95 个未定义符号，全部可在 `R8_150.sym` 解析（缺失 0），无跨模块依赖
- `autoexec.bin` 全文件 XOR == 0，尾部 magic `E12FFF13` 通过

## 使用

直接 robocopy 整个目录到 SD 卡根（原 `autoexec.bin` + `ML\` 可先删），插读卡器拷完用 `Write-VolumeCache` 刷新。
中文菜单对照见 `../docs/R8_150_精简版_中文对照卡.md`。

## 回滚

用 `../R8_150_SD_CARD_bootfix/` 覆盖回卡即可恢复 7 模块完整版。
