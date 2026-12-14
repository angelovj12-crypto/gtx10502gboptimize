# Vodka NoMesh v0.7.1 (bb816978) — V100 真实显卡实测报告

测试机：Tesla V100-SXM2-16GB / Intel Core Ultra 7 265K / 32 GB / Windows 11 26200 / 驱动 582.78
测试时间（本地 UTC+8）：2026-12-14 13:33 – 14:46
测试人：本地 AI 测试工程师（只做实测取证，未修改任何代码，未发布 Release）

---

## 1. 结论摘要

| 项目 | 结果 | 说明 |
| --- | --- | --- |
| 完整源码重建（本机） | ✅ | `cargo build --locked --release -p larp`，生成树 source tree `1e703d46…` |
| 冷缓存启动 | ✅（成本很高） | 首次需编译 **3423–3672** 条管线，约 **8–10 分钟** |
| 读档进入 Prologue 场景 | ✅ | `(Autosave) Prologue (1%)` 12/13/26 14:07 |
| 可操控 gameplay | ⚠️ 部分 | 进入剧情场景与暂停/设置菜单可操作，**未做移动/交互验证**（见 §7） |
| 稳定性（本次） | ✅ | 3 场会话共约 63 分钟，**0 次 device removed / 0 次 panic / 0 条 ERROR** |
| 光照 | ✅ 正常 | 见 §5.1，室内荧光 + 窗户日光逆光、体积光、门框高光均正常 |
| 手机界面 | ❌ 未测 | 唯一存档停在 Prologue 1%，场景内无手机入口（见 §5.2） |
| 帧生成（FSR 2x） | ⚠️ 已启用但未见帧率翻倍 | 见 §5.3 |
| 显存 | ✅ 无压力 | 峰值 7612 MB / 预算 15370 MB |
| 相比 0.8.5 | 基本持平（-1.3 fps，同一存档/画质） | 见 §6 |

**一句话**：v0.7.1 `bb816978` 在 V100 上可完整编译、启动、读档、渲染，本轮未复现 `accc1ac` 的 device removed 闪退；主要代价是冷缓存编译时间显著变长，FSR 帧生成在 V100 上仍看不到实效翻倍。

---

## 2. 构建与部署

```
branch      = vodka-latest-audit-dev
commit      = bb816978
source_tree = 1e703d4619ac962e802d45c8a23d4eac4b4548f3
ledger      = full071-audit.json
vodka.exe   = 29,716,992 bytes
sha256      = 7D0C9695869EEAC9D15621E470D49D4EECADD174954BC5AEFC021C7AC69F8151
built       = 2026-12-14 13:33:04
```

- 生成树：`wt-071\vodka-071`（`python tools\prepare-vodka070-full.py --vodka ..\larp-nomesh-patch\vodka-base --out vodka-071 --ledger full071-audit.json`）
- 编译：`LARP_FFX_DIR=D:\GTA6.CYBERLEEK\build\ffx-sdk-v240`，`cargo build --locked --release -p larp`
- 部署目录：`deploy4`（独立目录，未混用旧产物；`shader-replace` 206 个 dxil，日志读到 `usable=94 wide=94 no_ray=8`）
- 启动命令：

```
deploy4\Launch-LARP-NoMesh.ps1 -GameExe D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK\game_scarlett_master.exe \
  -Adapter V100 -CardBudget 14848 -Resolution 1280x720 -DisplayMode windowed
env: LARP_LAZY_PIPELINES=1 LARP_NO_HOLD=1 LARP_LANGUAGE=zh-CN
```

- 画质配置（`data\7952987A\settings.ini`）：`resolution=1280x720`、`display_mode=windowed`、`upscaler=fsr`、`upscaler_mode=quality`、`frame_generation=2x`、`frame_generator=fsr`（日志确认 5 项生效）
- 基线：`pkg085\clean` = **v0.8.5-vodka @ 2a724bba509957cdc76980daaeb6b5ef175f8706**，复制同一份 `data`（同存档/同设置）到 `deploy085` 运行

---

## 3. 会话时间线

| 时间 (UTC+8) | 事件 | 日志 |
| --- | --- | --- |
| 13:33:12 | 首次启动失败：**磁盘空间不足**（`shader cache: write failed … os error 112`），删掉 deploy/2/3 的 cache 释放约 5.3 GB 后重试 | `logs/larp-20261214-133312.log` |
| 13:38:06 | 会话 1 启动（默认上采样 / TAAU） | `logs/larp-20261214-133806.log` |
| 13:40–13:55 | 加载界面 “Compiling pipelines 857/2658 … 3041/3665”→ 编译完成 | `screenshots/a71-01.png`、`a71-09-compiled.png` |
| 13:48 | 场景已可见（监狱室内/窗外日落），管线仍在后台编译 | `screenshots/a71-05-scene.png` |
| 13:58 | 暂停菜单正常（Map/Game/Store/Help/Photo Studio/Settings） | `screenshots/a71-10-pause.png` |
| 14:00 | 尝试打开手机（`Up`）：无任何 UI，Proablogue 场景无手机入口 | `screenshots/a71-11-phone-up.png` |
| 14:02:41 | 正常关闭（WM_CLOSE，`title: ending`） | — |
| 14:05:34 | 会话 2 启动（FSR quality + FSR 帧生成 2x） | `logs/larp-20261214-140534.log` |
| 14:11:25 | 暂停 → Game → Load Game，列表显示 `(Autosave) Prologue (1%)` | `a71-12`、`a71-13`、`a71-14` |
| 14:12:26 | 读档完成，场景 2934 draws / 30 fps | `a71-15-fg-scene.png` |
| 14:18:01–14:19:01 | 60 s 采样：28 fps / 35.6 ms / 4506 draws / 7612 MB | `samples/samples-071-fg.csv` |
| 14:19:18 | 暂停菜单（FG 下）正常 | `a71-17-fg-pause.png` |
| 14:20 | 进入 Settings → CAMERA 页（FOV/Roll/网格），场景继续渲染 | `a71-18-fg-settings.png` |
| 14:23:31 | 正常关闭 | — |
| 14:24:57 | 0.8.5 基线启动（同 data、同 settings） | `baseline-085/logs/larp-20261214-142457.log` |
| 14:31–14:36 | Account Picker → 主菜单 → Continue（Prologue）→ Game/Load 读同一存档 | `b085-01`…`b085-08` |
| 14:38–14:42 | 监狱食堂场景（27–29 fps / ~4600 draws / 7616 MB） | `b085-13-scene.png` |
| 14:42:57–14:43:57 | 60 s 采样：29.3 fps / 34.0 ms / 4199 draws / 7615 MB | `baseline-085/samples-085.csv` |
| 14:45:44 | 正常关闭 | — |

---

## 4. 稳定性

- 三场会话合计约 63 分钟连续运行，**日志中 `0x887A0005`、`device removed`、`panicked`、`ERROR` 全部为 0**。
- 与 `accc1ac` 对比：上一轮同机 3/3 次 device removed（38 s / 86 s / 170 s），本轮 0/3。
- 唯一 WARN（非致命）：1 条 compute 着色器 `e4a9f58e3acfcf7b` 翻译被拒 —
  `a group barrier in a loop each lane leaves on its own … lane pairs refused`，该管线的 draws 被丢弃（`larp_gpu::list: indirect execution: dropped`）。属已知翻译限制，不影响进入场景，但会在该特效上少画一批 draw。

## 5. 用户指定重点

### 5.1 光照 ✅
- 监狱室内：天花板荧光灯、墙面/床铺/金属门框高光、阴影方向一致；窗外日落逆光与体积光正常（`a71-05-scene`、`a71-09-compiled`、`a71-15/16-fg-scene`）。
- 窗面可见链网/脏玻璃纹理 + 上采样噪点，判断为纹理与 FSR 上采样副作用，非渲染错误。
- 0.8.5 同场景（`b085-13-scene`、`b085-14-scene`）光照表现一致，未见 v0.7.1 特有回归。

### 5.2 手机界面 ❌ 未测（如实标注）
- 现有唯一存档为 `(Autosave) Prologue (1%)`：角色处监狱剧情段落，按 `Up` 无任何 UI（`a71-11-phone-up.png` 为证）。
- 未在 `New Game` 或更后进度存档上重试（本轮时间用于 FG / 0.8.5 对比）。**手机 UI 本轮没有有效证据，不能判定通过。**

### 5.3 帧生成（FSR 2x）⚠️ 已启用，未见翻倍
日志证据（`larp-20261214-140534.log`）：

```
dlss  frame generation by FSR at the start, 1 generated to each frame (2x)
dlss  dlssfg: FSR frame generation: on
dlss  frame generation by DLSS not there: slIsFeatureSupported result 6 - No supported GPU found
dlss  frame generation by MVFG available: at most 3 generated to each frame (4x)
dlssfg_ms ≈ 0.7–1.0 ms, present_ms = 0.0
times between presents over 145 frames: shortest 34.0 ms, median 35.1
```

- 实际 present 间隔 35 ms（≈28 fps），**与未开 FG 的 33.3 ms 相比没有翻倍**，反而更慢（FSR FG 自身约 2.3 ms/帧开销 + 显存 +750 MB）。
- 0.8.5 同配置表现相同（`frame generation by FSR at the start … (2x)`，实际 29.3 fps）。
- 结论：**配置被接受、管线在跑，但 V100 上没有观测到帧率翻倍**；不排除需要特定 present 路径或在其它场景才生效，需后续单独定位，本轮不作“FG 成功”结论。

### 5.4 显存占用 ✅
| 场景 | in use | budget | 备注 |
| --- | --- | --- | --- |
| 冷缓存编译期 | 6725–6757 MB | 15370 MB | GPU 97–98% |
| TAAU 场景 | 6854 MB | 15370 MB | pipeline cache entries 81584 / shader cache 18722 |
| FSR + FG 2x 场景 | 7567–7612 MB | 15376 MB | frame generation 59 MB、pipeline cache 83588 |
| 0.8.5（同配置） | 7572–7616 MB | 15376 MB | — |

未出现 OOM / 分配失败；FG 额外占用约 750 MB。

## 6. 性能对比（V100 / 1280x720 / windowed / CardBudget 14848 / 同一存档同一段落）

| 版本 | 上采样 / FG | 采样时长 | fps | ms/frame | draws | VRAM |
| --- | --- | --- | --- | --- | --- | --- |
| v0.7.1 `bb816978` | TAAU（默认）/ 关 | 44 点 | **30.0** | 33.3 | 4373 | 6854 MB |
| v0.7.1 `bb816978` | FSR quality / FSR 2x | 29 点 | **28.0** | 35.6 | 4531 | 7607 MB |
| v0.8.5 `2a724bb` | FSR quality / FSR 2x | 29 点 | **29.3** | 34.0 | 4199 | 7615 MB |

日志分钟统计对照：
- v0.7.1（会话 1）：`minute 19/20: in the world 30.0 fps with 0.0 ms a frame waiting for the GPU`
- v0.7.1（会话 2，FG）：`minute 16/17: in the world 26.1 fps with 21.8–22.0 ms a frame waiting for the GPU`
- v0.8.5（FG）：`minute 19: 28.9 fps with 9.3 ms … / best minute 30.0 fps with 0.1 ms`

**结论**：同画质同存档下 v0.7.1 比 v0.8.5 低约 **1.3 fps（-4.4%）**，draws 多约 330（相机机位略有差异，非逐帧同机位）；显存基本持平（-8 MB）。在 30 fps 上限（游戏输出锁 30）附近，两者都贴着上限跑，差异主要体现在 FG 开启时的 GPU 等待时间（v0.7.1 21.8 ms vs v0.8.5 9.3 ms）。

**注意**：两次采样不是逐帧同机位（0.7.1 在靠窗床铺机位，0.8.5 在食堂/走廊机位），draws 与画面内容有差异，该对比是“同存档同段落”级别的近似，不是像素级 A/B。

## 7. 未验证 / 未覆盖（不做通过判定）

1. **手机界面**：无有效截图（见 §5.2）。
2. **角色移动/交互**：本轮只验证到“进入剧情场景 + 暂停/设置菜单可操作”，未用 `WASD` 走位并比对位置变化，不能宣称“完全可操控”。
3. **长时间稳定性**：单场最长约 24 分钟，未做 1 小时以上压力测试。
4. **开放世界段落**：唯一存档停在 Prologue 1%，未覆盖城市/载具/人群。
5. **FG 翻倍**：未观测到，未定位原因。
6. **对比机位**：见 §6 注意事项。

## 8. 产物清单

```
audit-bb816978/
├── REPORT.md                    本报告
├── build-commit.txt             v0.7.1 部署构建信息
├── full071-audit.json           生成树 ledger
├── logs/
│   ├── larp-20261214-133312.log 首次启动（磁盘满失败）
│   ├── larp-20261214-133806.log 会话 1（TAAU，24.6 分钟）
│   └── larp-20261214-140534.log 会话 2（FSR + FG 2x，18 分钟）
├── samples/
│   ├── samples-071-loadscene.csv 冷缓存编译期（fps 列因采样脚本旧正则失效，未用于结论）
│   ├── samples-071-prison.csv    TAAU 场景 60 s
│   └── samples-071-fg.csv        FSR + FG 场景 60 s
├── baseline-085/
│   ├── build-commit.txt          v0.8.5 构建提交 2a724bb
│   ├── version.txt               VERSION.txt
│   ├── samples-085.csv           0.8.5 同配置 60 s
│   └── logs/larp-20261214-142457.log
└── screenshots/                  a71-*（v0.7.1 20 张）与 b085-*（0.8.5 基线 9 张）
```

## 9. 复现要点

1. `wt-071` 检出 `vodka-latest-audit-dev`（`bb81697`），准备生成树并 `cargo build --locked --release -p larp`。
2. 新建独立部署目录，替换 `vodka.exe` + `shader-replace`，写入 `BUILD-COMMIT.txt`。
3. 冷缓存首启需 8–10 分钟编译 3423–3672 条管线，**磁盘至少预留 3 GB 以上**（本轮曾因磁盘满首启失败）。
4. `settings.ini` 设 `upscaler=fsr`、`upscaler_mode=quality`、`frame_generation=2x`、`frame_generator=fsr`，否则 FG 会被拒（非 TAAU 上采样是前提）。
5. 读档路径：Esc → Game → Load Game → `(Autosave) Prologue (1%)`。
6. 采样：`sample.ps1 -Seconds 60 -Out <csv>`（nvidia-smi + 窗口标题正则 `([\d.]+) ms/frame`）。
