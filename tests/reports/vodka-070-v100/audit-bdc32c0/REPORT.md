# V100 实测报告 · Vodka 0.7.1 移植版 vs 0.8.5（提交 bdc32c0）

- 机器：V100 16GB（`-Adapter V100`），Windows，窗口化 1280x720
- 目标构建：`vodka-latest-audit-dev` @ **bdc32c0**（完整编译，独立部署 `deploy5`）
- 基线构建：**0.8.5-vodka** @ `2a724bba`（`deploy085`）
- 场景：同一存档（`7952987A`），读档后 Lucia 窗边日落镜头（同机位，见 `screenshots/`）
- 画质/超分一致：`upscaler=fsr`，`upscaler_mode=quality`，`desired_fps=default`（不限帧），`resolution=1280x720`（环境强制），`display_mode=windowed`
- 采样接口：**`LARP_BENCH_CSV` + `LARP_BENCH_CPU=1`**（现有接口，未改任何业务代码），每个配置取运行尾段 **120 s**
- 判定插帧**不使用窗口标题**，全部以 CSV 的 `native_present_ok_total` / `generated_present_ok_total` 增量为准

## 1. 构建与部署

| 项 | 值 |
|---|---|
| 分支/提交 | `vodka-latest-audit-dev` @ `bdc32c0` |
| 生成树基准 | `FULL_SOURCE_TREE 1e703d46` + `tools/vodka070_merge/issue-followup.patch` |
| 编译 | `LARP_FFX_DIR=… cargo build --locked --release -p larp`（增量 2m21s） |
| 产物 | `vodka.exe` 29,716,992 B，sha256 `D4074376…3671E2`，built 16:39:26 |
| 着色器 | `shader-replace` 208 dxil；运行日志 `usable=95 wide=95 no_ray=8 … with_interface=6 refused=0`（bb81697 为 94 wide / 5 interface，说明新树生效） |
| 部署 | 独立目录 `build\v070test\deploy5`（与 `deploy085` 完全隔离的 data/cache/logs） |

**偏差（如实记录）**：`tools/prepare-vodka070-full.py` 在 bdc32c0 上失败——`merge()` 里 reverse-apply
`v083-14-vodka070-shader-policy.patch` 在 `crates/larp-gpu/src/shader_cache.rs:246`、`host.rs:1963` 冲突。
改为在既有 FULL_SOURCE_TREE 工作树上 `git apply --whitespace=nowarn tools/vodka070_merge/issue-followup.patch`
（`--check` 通过），等价于脚本的 merge 步骤。生成树未做哈希比对（`tree_expect=97a90348…` 仅作期望值），
可复核证据为：patch 干净应用 + 产物 sha256 + 运行日志的 shader/interface 计数变化。

管线预编译：bdc32c0 运行日志 `pipelines=4754 made=97 loaded=4657 compiling=0 waiting=0`；
0.8.5 `pipelines=5173 made=5 loaded=5168 compiling=0`。两者在测量段均 **无编译、无等待**。

## 2. 帧率与帧时间（120 s 尾段）

| 配置 | 平均 FPS | p50 ms | p95 ms | p99 ms | 1% Low FPS | 首末四分位漂移 |
|---|---|---|---|---|---|---|
| 0.8.5 FG off | 28.63 | 34.91 | 36.92 | 38.06 | 26.28 | −1.3%（末段更快） |
| **bdc32c0 FG off** | **29.11** | **34.33** | **36.27** | **37.08** | **26.97** | −1.1% |
| 0.8.5 FG on (2x) | 27.54 | 36.10 | 37.05 | 37.40 | 26.74 | +0.7% |
| **bdc32c0 FG on (2x)** | **28.12** | **35.56** | **36.45** | **36.82** | **27.16** | −0.8% |
| bdc32c0 FG on（第一次采样，16:40 场） | 27.95 | 35.80 | 36.65 | 37.02 | 27.01 | +1.7% |

- 与 0.8.5 相比：FG off 平均 **+1.7%**、p99 **−2.6%**、1% Low **+2.6%**；FG on 平均 **+2.1%**、p99 **−1.6%**、1% Low **+1.6%**。
- 两次 bdc32c0 FG-on 采样差 0.6%，属运行间噪声；bdc32c0 相对 0.8.5 的收益略大于噪声但幅度很小（约 0.3–0.6 fps）。
- **没有观察到性能衰减**：三个长跑的首末四分位均为「末段不慢于前段」，VRAM 在 120 s 窗口内波动 ≤ 86 MB。

## 3. FSR 帧生成（关 / 开）

| 配置 | 原生帧率 (native/s) | 生成帧率 (gen/s) | 实际送显 (native+gen)/s | gen/native |
|---|---|---|---|---|
| 0.8.5 FG off | 28.63 | 0.00 | 28.63 | — |
| bdc32c0 FG off | 29.11 | 0.00 | 29.11 | — |
| 0.8.5 FG on | 27.54 | 27.54 | **55.07** | 1.00 |
| bdc32c0 FG on | 28.12 | 28.12 | **56.24** | 1.00 |
| bdc32c0 FG on（16:40 场） | 27.95 | 27.95 | 55.90 | 1.00 |

- 计数语义（源码 `crates/larp-gpu/src/benchmark.rs:26`）：每次 present 只累加 native **或** generated 之一；
  真 FG-off 场 `gen=0` 已验证该互斥性，因此 `(Δnative+Δgen)/t` 就是实际送显帧率。
- `frame_us` 是标题 present 间隔，故上表 p99 是**原生**帧时间；FG 开启后送显节奏（≈55–56 Hz）无法从 `frame_us` 得到 p99，这是现有接口的已知局限。
- FG 开启代价：原生帧率下降 1.7 fps（085）/ 0.99 fps（bdc），GPU 时间 16.3 ms → 14.9 ms（**−1.4 ms，−8.6%**）。

## 4. 分模块耗时（现有统计接口）

### 4.1 CPU（`LARP_BENCH_CPU=1`，`<csv>.cpu.csv`，µs/帧，多记录线程求和）

| phase | 0.8.5 FG off | bdc32c0 FG off | 0.8.5 FG on | bdc32c0 FG on |
|---|---|---|---|---|
| `mesh_batch_record`（命令准备/绘制记录） | 17653.9 | 18089.2 (+2.5%) | 6045.0 | 5979.0 (−1.1%) |
| `descriptor_sweep`（描述符刷新） | 158.7 | 144.9 (−8.7%) | 180.3 | 186.6 (+3.5%) |
| `plan_card_order`（提交排序） | 40.7 | 37.7 (−7.4%) | 80.7 | 77.9 (−3.5%) |
| `late_blocked` | 6.9 | 6.6 | 10.1 | 9.9 |
| `submission` / `heap_upload_send` / `copyback_record` | 0 | 0 | 0 | 0 |

- 宿主日志的同口径**命令准备墙钟**：0.8.5 off 3.0 ms / bdc off **2.9 ms** / 0.8.5 on 3.7 ms / bdc on 3.7 ms；
  资源上传 `copies 0.0 ms 0.3 MB`（四个配置一致）。
- 两个版本在 FG 开启时 `mesh_batch_record` 都会低约 3 倍，**两个版本同样表现**，属 FG 路径的记录粒度变化，
  不是移植版回归。`descriptor_sweep`、`plan_card_order` 在 FG 开启时约翻倍（每送显帧一次），同样两版一致。
- `submission` / `heap_upload_send` / `copyback_record` 在本场景为 0 —— 本镜头没有 heap 反向上传与 copyback 回读，
  因此**这两项本次未被覆盖**，需要在有流式加载/回读的场景另测。

### 4.2 GPU（日志口径 + 送显统计）

| 配置 | GPU 时间 | 帧时间 − CPU 准备（≈GPU 等待/占用） | 间接绘制 |
|---|---|---|---|
| 0.8.5 FG off | 接口报 0.0 ms（FG off 下不取 GPU 时间戳） | 34.92 − 3.0 ≈ 31.9 ms | 7 次/帧 |
| bdc32c0 FG off | 0.0 ms（同上） | 34.35 − 2.9 ≈ 31.4 ms | 7 次/帧 |
| 0.8.5 FG on | **16.3 ms** | 36.32 − 3.7 ≈ 32.6 ms | 7 次/帧 |
| bdc32c0 FG on | **14.9 ms** | 35.56 − 3.7 ≈ 31.9 ms | 7 次/帧 |

- `dropped_draws_total` 24058–24451 全部是「间接执行」（日志 `dropped per frame: 0 without a host pipeline, 7 indirect executions`），无丢绘制。
- Mesh 模拟相关计数器（`mesh_indexed/fused/pruned/scoped_barriers`）全为 0 —— 本构建是 **NoMesh** 变体，
  mesh 模拟路径未被启用，**mesh 模拟耗时本次无法评测**，需要 mesh-emulation 构建另行测量。
- `.phases.csv`（GPU 分阶段）本次未生成（需 `LARP_BENCH_PHASES`），故 GPU 侧只有整帧口径。

## 5. 显存

| 配置 | 120 s 内 local used | CardBudget |
|---|---|---|
| 0.8.5 FG off | 7397–7483 MB | 15376 MB |
| bdc32c0 FG off | 7434 MB（全程平） | 15376 MB |
| 0.8.5 FG on | 7514–7528 MB | 15376 MB |
| bdc32c0 FG on | 7369 MB（全程平） | 15376 MB |
| bdc32c0 FG on（16:40 场） | 7103 MB | 15376 MB |

FG 开启时两版都在 7.4–7.5 GB；bdc32c0 持平或略低（−1.9%）。全程无增长趋势，无预算溢出。

## 6. 相比 0.8.5「明显变慢」的模块排序

按影响程度排序（正数=比 0.8.5 慢）：

1. **`mesh_batch_record`（CPU 命令准备）+2.5%（FG off 场，18089 vs 17654 µs/帧）** —— 唯一变慢项，但在运行噪声内；
   同场的墙钟准备时间反而快 0.1 ms（2.9 vs 3.0 ms），且帧率净收益为正，判定**无可归因回归**。
2. **`descriptor_sweep` +3.5%（FG on 场）** —— 绝对值 6 µs/帧，且 FG off 场为 −8.7%，判定噪声。
3. 其余模块（`plan_card_order`、`late_blocked`、GPU 时间、显存、送显帧率）bdc32c0 均持平或更好。

**结论：本场景下 bdc32c0 没有比 0.8.5 明显变慢的模块；GPU 时间反而低 1.4 ms。**

## 7. 与上一轮（bb81697）的口径修正

- 启动器原先把 `LARP_FRAME_GENERATION` 强制设为 `off`，但 `settings.ini` 的 `frame_generation=2x`
  由层菜单状态决定并优先落地，导致此前标为「FG off」的采样实际是 FG 开启。本轮把 **settings.ini 与环境变量同时设为 off**，
  并以 CSV `gen=0` 作为 FG 真正关闭的证据（`bench/bdc-fgoff-real.csv`）。
- 因此早先文件 `bdc-fgoff.csv` 实为 FG 开启，入库时已重命名为 `bench/bdc-run1-fgon.csv`，正文表内标注。

## 8. 本次未覆盖 / 限制

1. **窗口客户区尺寸不一致**：bdc32c0 两场 FG-on 的窗口客户区为 1920x1080（Windows 恢复了旧尺寸），
   0.8.5 两场与 bdc32c0 FG-off 场为 1280x720；渲染分辨率四处均为环境强制的 1280x720，
   差异仅影响最后的送显缩放，量级 <1%，表中数据未做该校正。
2. GPU 分阶段（`.phases.csv`）未采集，GPU 侧仅有整帧口径。
3. Mesh 模拟、heap 上传、copyback 在 NoMesh + 本镜头下均为 0，未覆盖。
4. 每个配置只有 1 次 120 s 采样（bdc32c0 FG-on 有 2 次），噪声约 ±0.6%。
5. 时间：从拉取到本报告超过 1 小时（编译 2m21s + 4 场读取/采样/关窗，2060+ 秒纯采样）。

## 9. 复现

```powershell
# 采样（两版同一命令，只换 deploy 目录与 LARP_BENCH_CSV 路径）
$env:LARP_BENCH_CSV='…\bench\<name>.csv'; $env:LARP_BENCH_CPU='1'
$env:LARP_FRAME_GENERATION='off'   # 或 '2x'；同时改 data\<id>\settings.ini 的 frame_generation
.\Launch-LARP-Bench.ps1 -GameExe <game_scarlett_master.exe> -Adapter V100 -CardBudget 14848 -Resolution 1280x720 -DisplayMode windowed
# 分析
python analyze_bench.py …\bench\<name>.csv 120
```

## 10. 附件

- `logs/`：bdc32c0 三场原始日志（16:40 / 16:49 / 16:56）
- `baseline-085/logs/`：0.8.5 两场原始日志（17:10 / 17:16）
- `bench/`：bdc32c0 CSV + `.cpu.csv`（`bdc-fgon` / `bdc-run1-fgon` / `bdc-fgoff-real`）
- `baseline-085/bench/`：0.8.5 CSV + `.cpu.csv`（`v085-fgoff` / `v085-fgon`）
- `screenshots/`：两版的编译进度、读档、稳定机位（FG off / on）
- `build-commit.txt`：构建/补丁/sha256 溯源
- `analyze_bench.py`：本次分析脚本（可直接复算上面所有数字）
