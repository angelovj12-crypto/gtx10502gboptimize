# Vodka 0.7.0 NoMesh 全量移植版 — Tesla V100 实机测试报告

测试时间：2026-12-13（本地时间）
测试执行：独立测试流程（自动注入输入 + 窗口标题 / nvidia-smi 遥测 + 日志取证）

## 0. 结论摘要（先看这里）

| 项目 | 结果 |
| --- | --- |
| 源码全量移植（`tools/prepare-vodka070-full.py`） | **通过**，产出 `full070.json`，71 个冲突文件已解决 |
| Release 编译（vodka.exe / vodka-launcher.exe） | **通过** |
| 独立部署（新 exe + 全量 shader-replace） | **通过**，见 `BUILD-COMMIT.txt` / `VERSION.txt` |
| 启动、Onboarding、片头过场渲染 | **通过** |
| XeSS 2.0.2 / XeSS Frame Generation 2x / F10 叠加层 | **通过**（初始化成功，F10 面板显示生效） |
| **进入可操作角色 gameplay** | **未达成**（3 次原生分辨率运行均在片头过场阶段 GPU DEVICE_REMOVED） |
| P0 渲染正确性 | 部分通过，其余 **未测试**（未进入可操控场景） |
| P1 稳定性 | **未通过**（1280×720 三次分别 34 / 9.5 / 7.8 分钟后 `0x887A0005`；1664×936 XeSS 运行 ≥15 分钟未崩） |
| P2 超分/帧生成 | TAAU、XeSS、XeSS FG 通过；FSR / DittoSR / FSR FG 未启用测试；DLSS FG 不可用（无 Streamline） |
| P3 性能 | 已采集两种配置（片头过场场景，非 gameplay） |

**核心风险**：本移植版在 V100 上会在开场 montage / 片头过场稳定触发
`host GPU device removed (0x887A0005)`，进程退出码 `-2005270523`，从未进入可操控角色场景。
这是阻断性缺陷，需要在移植侧定位（本报告只取证、不修改渲染算法）。

> **更新（2026-12-13 14:55 起，新代码 7d33c52 重测）**：Load Game 已修复，可读取用户提供的存档并进入
> 可操控场景（稳定 ≥8 分钟，30 fps / 4100–4700 draws/frame，未崩溃）；但 **New Game 路径仍 100% 闪退**
> （2/2 次在确认新游戏后 33 s / 35 s 触发 `0x887A0005`）。手机测试因 New Game 崩溃 + 读档场景无手机入口
> **未完成**。详见 §9。

## 1. 环境

- GPU：Tesla V100-SXM2-16GB，驱动 582.78，VBIOS 88.00.4f.00.09
- OS：Windows 11 专业版 10.0.26200
- 游戏：`game_scarlett_master.exe`（GTA V Enhanced / Series X 1.0.2.1，构建 b99f876b…）
- `vodka.exe`：29,071,872 字节，构建于 2026-12-13 12:54:42
- 移植信息：`port=a4154ff25afe4885676d85097b9d27c4b4bcfaa7`，
  `source_tree=c1a7626061c76cb07d473e32b16c2f3d22406198`，
  上游 `vodka_commit=ad61e45734ef790fe2de3f16e425eb566e48fc2d`，
  基线 `replay_scaffold_commit=8c65543e1b02bdb7c3c84e28a6f285f5685c7121`，
  `resolved_conflict_files=71`，`production_ready=false`（脚本自述值）
- 部署：独立目录，仅使用本次编译产物；`shader-replace` 根目录 108 个 dxil，
  `heap-2097152/`、`no-ray/`、`nvidia-od/` 三个子目录与构建产物逐一比对一致
- 启动参数：`-Adapter V100 -CardBudget 14848`，
  `LARP_LAZY_PIPELINES=1`、`LARP_NO_HOLD=1`、`LARP_LANGUAGE=zh-CN`；
  性能与稳定性测试均 **未开启** D3D12 Debug Layer，仅 `run2` 开启 `-DebugDred` 用于取证

## 2. 运行记录

| 运行 | 启动 | 结束 | 时长 | 分辨率/特性 | 结果 |
| --- | --- | --- | --- | --- | --- |
| run1 | 12:59:35 | 13:33:44 | 34 min | 默认（TAAU，30 fps 上限） | `DEVICE_REMOVED 0x887A0005`，退出码 `-2005270523` |
| run2 | 13:34:40 | 13:44:10 | 9.5 min | 同 run1 + `-DebugDred` | 同左，DRED 取证（`logs/run2-dred.log`） |
| run3 | 13:49:10 | 13:56:59 | 7.8 min | 1280×720 窗口化，TAAU | 同左（`logs/run3-larp.log`） |
| run4 | 13:59:15 | ≥14:14（持续运行） | ≥15 min | 1664×936，XeSS Balanced，XeSS FG 2x | **未崩溃**，仅采集数据（`logs/run4-larp.log`） |

三次崩溃点均位于开场 montage / 片头过场（2500–4500 draws/frame，GPU 利用率 95–99%），
崩溃前无 D3D12 Debug Layer 消息，`breadcrumbs` 为空（当前批次尚未完成），
`32 lists` 在飞行中、`1 submissions sent ahead`。系统事件日志中 **未出现** TDR 事件 4101/4102，
即不是 Windows 超时复位，而是驱动级设备移除/GPU 故障。

启动时另有 14 条
`shader replacement <hash> is retired; the translation is used`
——本版部分预编译着色器替换未命中，回落到翻译路径（功能可用，但与设计预期不一致，建议移植侧核对）。

## 3. P0 渲染正确性

| 项目 | 结果 | 说明 |
| --- | --- | --- |
| 皮肤/角色蓝白高光异常 | **通过（仅过场样本）** | 过场人物皮肤、衣物颜色正常，无蓝白荧光；未在可操控角色下复验 |
| 光照与红绿灯阴影消失 | **未测试** | 未进入可操控城市场景 |
| 手机屏幕渲染 | **未测试** | 无操控权；暂停菜单中无手机入口 |
| 地图紫色/贴图缺失 | **未测试** | 暂停菜单 Map 未加载世界，无有效样本 |
| 镜子黑反射 | **未测试** | — |
| 金属反射噪点 | **未测试** | — |
| 窗户过曝 | **未测试** | 过场室内窗光正常，但样本不足，不计入通过 |
| 几何闪烁/穿插 | **未观察到**（过场） | 过场镜头无异常，需 gameplay 复验 |
| F10 叠加层 | **通过** | 面板正常显示 1664×936 / xess / balanced / 2x / xess，见截图 06 |

## 4. P1 稳定性

| 项目 | 结果 | 说明 |
| --- | --- | --- |
| ≥15 分钟连续运行 | **未通过（原生分辨率）** | 1280×720 三次运行 34 / 9.5 / 7.8 分钟后 `0x887A0005`；1664×936+XeSS 运行 ≥15 分钟未崩 |
| 驾驶穿越 | **未测试** | 未进入 gameplay |
| 碰撞 | **未测试** | — |
| 手机/地图/设置反复开关 | 设置菜单部分通过 | 暂停菜单 + F10 层反复开关正常；手机/地图未测试 |
| 进出室内 | **未测试** | — |
| 存档写入 | 通过（自动存档目录已生成） | `data/7952987A/saves/…/Player`（v4）已写入 |
| 存档读取 | **未通过（不可用）** | 暂停菜单 → Game → Load Game 显示 `NO SAVED GAMES`（截图 03），与磁盘上存档不一致，需移植侧确认存档枚举 |
| 显存增长 | 观察项 | 1280×720 峰值 6.98 GB；1664×936+XeSS 峰值 8.35 GB（3 分钟内 7.4→8.3 GB 后稳定，未观察到无上限增长） |
| 退出/重启 | 部分 | 退出均为设备移除后异常退出，未做正常退出路径验证 |

## 5. P2 超分 / 帧生成

| 项目 | 结果 | 说明 |
| --- | --- | --- |
| 原生（TAAU） | **通过** | 1280×720 稳定 30 fps（锁帧），`logs/run3-larp.log` |
| XeSS | **通过** | XeSS 2.0.2 初始化成功，Balanced 渲染画面正确（截图 05 / 07） |
| XeSS Frame Generation | **通过（初始化+显示生效）** | XeSS FG 初始化成功，F10 显示 `frame_generation=2x / frame_generator=xess`；帧生成后的运动/延迟需 gameplay 复验 |
| FSR | **未测试** | 环境具备 FSR 2.x 能力，本轮未切换验证 |
| DittoSR | **未测试** | — |
| FSR Frame Generation | **未测试** | — |
| DLSS / DLSS FG | **不可用** | 日志明确 `frame generation by DLSS not there: Streamline is not set up`；未做任何硬件检测绕过 |

## 6. P3 性能（片头过场场景，非 gameplay）

| 配置 | 分辨率 | 超分 | FG | 采样 | 平均 FPS | 帧时间中位数 | 99th 分位（≈1% Low） | GPU 利用率（均/峰） | 显存峰值 | 缓存 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 1280×720 | TAAU（默认） | 关 | 80 次日志统计 | 30（锁帧上限） | 33.3 ms | 34.2 ms（最大 40.2） | 56.2% / 99% | 6.98 GB | 热（run1 已预热） |
| B | 1664×936 | XeSS Balanced | XeSS 2x | 159 次日志统计 | 26（22–31 波动） | 38.2 ms | 39.5 ms（平均 46.7，最大 147.4） | 82.7% / 99% | 8.35 GB | 热 |

说明：
- 该移植版默认 30 fps 上限，配置 A 已顶到锁帧，无法反映 GPU 余量上限；
- 1% Low 无法由 10 s 采样遥测精确计算，表中使用引擎日志 99th percentile 帧时间近似；
- 数据来源 `performance.csv`、`logs/telemetry-1280x720.csv`、`logs/telemetry-1664x936-xess.csv`，
  窗口标题即 `Americas | vodka <fps> fps <ms> ms/frame <draws> draws/frame`，非 OCR、非手工填写；
- 冷/热缓存：本机缓存已被 run1 预热，两配置均为热缓存（冷缓存启动耗时为首次运行约 4 分钟 PSO 编译，未单独计时）。

## 7. 未测项与原因（汇总）

1. 所有需要操控角色的 P0/P1 项 —— 未进入 gameplay（设备移除阻断）；
2. 手机、地图、镜子、金属反射、红绿灯阴影、窗户过曝 —— 同上；
3. FSR / DittoSR / FSR FG 切换 —— 未到可切换的稳定 gameplay 阶段，且用户要求不改渲染算法；
4. 驾驶穿越、碰撞、进出室内、反复开关 —— 同上；
5. 冷缓存性能基线 —— 未单独冷启动计时（仅记录首次 PSO 编译约 4 分钟现象）。

## 8. 复现与取证

```powershell
# 启动（本次实测命令）
$env:LARP_LAZY_PIPELINES='1'; $env:LARP_NO_HOLD='1'; $env:LARP_LANGUAGE='zh-CN'
& .\Launch-LARP-NoMesh.ps1 -GameExe <game_scarlett_master.exe> -Adapter V100 -CardBudget 14848 `
  -Resolution 1280x720 -DisplayMode windowed
# DRED 取证
& .\Play-LARP-NoMesh.cmd -GameExe <game_scarlett_master.exe> -Adapter V100 -CardBudget 14848 -DebugDred
```

崩溃关键日志（`logs/run2-dred.log` 尾部）：

```
host GPU failure: host GPU device removed after 1 submissions sent ahead of 32 lists
breadcrumbs (done/count, list) []
DXGI_ERROR_DEVICE_REMOVED 0x887A0005 (GPU 设备实例已经暂停)
vodka.exe exited with code -2005270523
```

文件清单：`environment.txt`、`full070.json`、`performance.csv`、`screenshots/`（7 张，已裁剪为仅游戏窗口）、
`logs/`：

- `run1-larp.log`（34 分钟运行至崩溃的完整日志，1.75 MB）
- `run2-dred.log`（开启 `-DebugDred` 的完整日志，3.35 MB）
- `run3-larp.log`（1280×720 崩溃日志）
- `run4-larp.log`（1664×936 + XeSS，仍在运行中的实时日志副本）
- `crash-excerpts.txt`（三次崩溃的关键行 + 各自日志尾部，便于快速定位）
- `telemetry-1280x720.csv`、`telemetry-1664x936-xess.csv`（窗口标题 FPS/帧时间 + nvidia-smi 采样）

未包含游戏本体、存档、exe/DLL、着色器缓存。

## 9. 新代码重测（2026-12-13 14:55–15:40，HEAD 7d33c52）

### 9.1 被测版本

- 分支 `vodka-performance-dev`，HEAD `7d33c5278c52ac6658d988f4b26211988c115fc2`（含
  “Harden GPU tile ordering and ambient descriptor validation; log save inventory”、
  “Apply runtime fixes to full Vodka 0.7.0 and exclude retired shaders”）
- 新树 `vodka-integration-r2/`（ledger `full070-r2.json`），`vodka.exe` 29,089,280 字节，构建 14:54:11；
  `shader-replace` 94 wide + 8 no-ray
- 独立部署 `deploy2/`（新 exe + shader-replace；`cache` 为空冷启动，首启重建 3765→3845 entries、
  首批 2653 pipelines，之后热缓存）；设置 `1280x720 / windowed / upscaler=taau / FG=off`
- 启动：`-Adapter V100 -CardBudget 14848`，`LARP_LAZY_PIPELINES=1`、`LARP_NO_HOLD=1`、`LARP_LANGUAGE=zh-CN`

### 9.2 测试 B：读取用户存档（通过）

- 修复前（旧树）Load Game 显示 `NO SAVED GAMES`；**新代码已可枚举并读取**用户提供的存档
- 读档后直接进入游戏内场景，出现 “Move around / Move the camera” 操控提示，可实际操作角色
- 该会话（`runC`，15:14:58–15:23:30）连续运行 ≈8.5 分钟 **未崩溃**，30 fps / 4100–4700 draws/frame；
  结束原因为测试流程误发 `WM_CLOSE` 正常关闭（`title: ending`），**不是崩溃**
- 证据：`screenshots-retest/01..06`、`shot-G9.png`、`logs-retest/runC-loadsave-stable.log`

### 9.3 测试 A：New Game → 闪退（未修复，2/2 复现）

| 次数 | 确认 START NEW GAME | 崩溃（GPU 设备移除） | 存活 |
| --- | --- | --- | --- |
| 1 | 15:03:40 | 15:04:13 | 33 s |
| 2 | 15:30:43 | 15:31:18 | 35 s |

命中路径：暂停菜单 → GAME → New Game → 确认 “START NEW GAME?” → Enter。
两次均先黑屏加载（`draws/frame` 骤降至 9），随后设备移除，未到达任何可操控场景。

崩溃签名（`logs-retest/runD-newgame-crash.log`）：

```
host GPU failure: host GPU device removed after 1 submissions sent ahead of 33 lists
  submission 87538 (graphics queue, fence 93748), lists 0..32
device removed: GPU 设备实例已经暂停 (0x887A0005)
exit code -2005270523
```

- DRED breadcrumbs 为空（未开启 GPU crash details 时无详情数据）；系统事件日志无 TDR 4101/4102
- 同一会话中的上一帧列表已含 `[mesh …, pixel …]` 捆绑，说明崩在新场景（监狱/新游戏初始化）的
  第一批 draw 提交上；`writer/title fence` 计数正常，无 order violation
- 另有 1 次（`runB`，15:14:23）在「读档可玩状态 → 按 Esc 打开暂停 → 尝试手机」期间同样触发
  `0x887A0005`，说明设备移除并非只发生在 New Game，暂停/UI 切换路径也存在风险

### 9.4 手机测试：未完成（如实标注）

- 本版 New Game 直接闪退，无法到达开放世界；读档进入的剧情/室内场景不开放手机入口，
  因此**没有有效的手机测试样本**
- 已从部署目录 `bindings.ini` 提取键位映射，供后续复测直接使用：
  `Menu=Esc`、`View=V`、`DpadUp=Up`、`DpadDown=Down`、`A=Shift/Enter`、`B=R/Backspace`、
  `X=Space/X`、`Y=F`、`LB=Tab`、`RB=Q`、`LS=Ctrl`、`RS=C`
- 结论：手机渲染 **未测试**（原因：新存档路径崩溃 + 读档场景无手机）

### 9.5 本轮结论

1. 存档枚举/读取缺陷已修复 —— 用户存档可加载并进入可操控 gameplay，长时间运行稳定；
2. **New Game 闪退是当前唯一阻断项**，签名与前轮片头过场崩溃一致（`0x887A0005`，33 lists 在飞）；
3. 手机、开放世界 P0/P1 项仍无法验证，因为所有进入开放世界的路径（新游戏）在 35 s 内崩溃。

证据文件：`screenshots-retest/`（10 张：读档场景 6 张 + New Game 确认/黑屏/剧情场景 4 张）、
`logs-retest/`（`runA-crash.log` 15:04:13、`runB-crash.log` 15:14:23、`runD-newgame-crash.log` 15:31:18、
`runC-loadsave-stable.log` 正常关闭）。
