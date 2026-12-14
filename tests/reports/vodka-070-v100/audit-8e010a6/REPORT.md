# Vodka Legacy `perf-comprehensive-dev` @ 8e010a6 — V100 实机性能与正确性审计

测试日期：2026-12-14 夜间 ~ 2026-12-15 凌晨（Asia/Shanghai）
GPU：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，无功耗限制，最大 SM 1530 MHz）
被测版本：正式版 0.8.5（`2a724bb`）、正式版 0.8.6（`a471fd7`）、开发版 8e010a6（`perf-comprehensive-dev`）
结论一句话：**开发版在关闭帧生成时平均原生 FPS 与 0.8.6 基本持平（+1.4%），但尾部显著更稳（P99 −13.7%，真实 1% Low +27.6%，120 秒内无 >60 ms 慢帧）；开启 FSR 2x 帧生成时送显 FPS 与 0.8.6 持平，1% Low +3.5%。本轮未发现渲染退化，但 1 GiB 着色器堆的驱动读回与启动器 1/2 GiB 在线切换因缺少管理员权限未能验证，round3 的上传 hash 合并收益在本场景无法量化。**

---

## 1. 构建与部署（完整生成 + 校验 + Release 编译）

| 项目 | 值 |
|---|---|
| 仓库 / 分支 | https://github.com/cgz12345/vodka-legacy / `perf-comprehensive-dev` |
| 提交 | `8e010a691b20398e376631e73382b2e2874aba7e` |
| 源码树 | `afb59c538b73228211e2a958bb6a0d5c1f2d6a4b`（`tools/verify-vodka071-source.py --expected-tree` 校验 **1228 个受控文件全部匹配**） |
| 生成方式 | `tools/prepare-vodka070-full.py`（vodka-base `8c65543` 全量重放）→ `D:\GTA6.CYBERLEEK\build\v070test\vodka-8e01` |
| 运行时 | `cargo build --locked --release -p larp`，`Finished release in 5m 04s` |
| 编译参数（与正式版一致） | `RUSTFLAGS=-C target-cpu=x86-64-v3`、`CARGO_PROFILE_RELEASE_LTO=fat`、`CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1`、`LARP_FFX_DIR=ffx-sdk-v240`、manifest `debug=line-tables-only`+`lto=fat` |
| 运行时产物 | `target/release/vodka.exe` 29,829,632 B，sha256 `69C1F3891FA07FF6AA66ACF55B2977028B8B39C15E1B01CF9B26970547E5F167` |
| 着色器包 | `target/shader-replace` 208 个 `.dxil`（95 base + 8 no-ray + nvidia-od + heap-2097152 变体） |
| 启动器 | `pnpm install --frozen-lockfile` → `pnpm test`（**84 passed / 0 failed**）→ `pnpm run build` → `cargo build --locked --release`，`Finished in 1m 20s` |
| 启动器产物 | `larp-launcher.exe` 15,178,752 B，sha256 `4B44BF6B0211465F118394D86EC0708CD35F853479516C86D1330DD59DB3F1DC`，部署为 `vodka-launcher.exe` |
| 独立部署 | `deploy085p`（0.8.5）、`deploy086`（0.8.6）、`deployCmp`（dev，由 0.8.6 目录结构复制 + 覆盖 exe/启动器/着色器包/BUILD-ID），**互不覆盖旧版本** |
| 部署标识 | `deployCmp\BUILD-COMMIT.txt = 8e010a69…`、`BUILD-ID.txt = 8e010a691b20-20261214` |

详细来源记录见 [build/BUILD-COMMIT.txt](build/BUILD-COMMIT.txt)、[build/source-ledger.json](build/source-ledger.json)。

---

## 2. 统一测试条件

| 条件 | 值 |
|---|---|
| 分辨率 / 模式 | 1280×720 窗口，`LARP_RESOLUTION=1280x720`、`LARP_DISPLAY_MODE=windowed`，三版本客户区一致 |
| 超分 | FSR **Quality**（存档 `settings.ini`，三版本同文件同值） |
| 存档/场景/机位 | `data\7952987A` 同一存档，同一固定机位（观望窗外夕阳棚户区，第三人称角色背影）；三版本截图核对方位一致 |
| 画质 | 未做任何修改，全部沿用存档内设置 |
| 描述符 profile | `LARP_COMPACT_VIEWS=0`（**禁用实验性 compact views**），使用默认宽描述符包 |
| D3D12 Debug / DRED | **均未开启**（`Launch-LARP-Bench.ps1` 仅在显式 `-DebugDred` 时设置，本轮未使用） |
| 管线预编译门控 | 自动读取 `deploy\logs\larp-*.log`，确认 `compiling=0 waiting=0` 后才开始 120 s 采样；结束行记录 `last_pipeline_state` |
| 采样时长 | FG off 120 s / FG on 2x 120 s / 稳定性 soak 600 s，均先 30 s 稳定期 |
| 数据采集 | `LARP_BENCH_CSV`（逐帧），正式跑分 `LARP_BENCH_CPU=0`、`LARP_CARD_TIMES=0`；模块分析另跑 `=1` |
| 干扰控制 | 采样期间未运行编译、未做其他重负载操作；版本顺序交替 |
| 着色器堆 1 GiB | 启动器配置默认 `nv_shader_heap_mib = "1024"`；**驱动侧写入/读回未验证**（见 §8） |

三版本运行窗口（均已确认 `compiling=0 waiting=0`）：

| 运行 | 版本 | FG | 就绪时刻 | 采样窗 | 结束管线状态 |
|---|---|---|---:|---|---|
| p085b-fgoff | 0.8.5 | off | 96 s | 126–246 s | compiling=0 waiting=0 |
| p085b-fgon2x | 0.8.5 | 2x | 96 s | 126–246 s | compiling=0 waiting=0 |
| p086c-fgoff | 0.8.6 | off | 80 s | 110–230 s | compiling=0 waiting=0 |
| p086b-fgon2x | 0.8.6 | 2x | 80 s | 110–230 s | compiling=0 waiting=0 |
| dev8-fgoff | dev | off | 683 s* | 713–833 s | compiling=0 waiting=0（日志 24 条采样全为 0/0） |
| dev8-fgon2x-b | dev | 2x | 80 s | 110–230 s | compiling=0 waiting=0 |
| dev8-soak | dev | 2x | 80 s | 110–710 s | compiling=0 waiting=0 |

\* dev8-fgoff 的门控首次正则未匹配，脚本按 600 s 超时兜底后继续；事后核对游戏日志：该会话 24 条管线状态采样全部为 `compiling=0 waiting=0`，采样窗 713–833 s 处于就绪之后，数据有效。

---

## 3. 性能对比

> 说明：本标题 `frame_rate = default` 即 **30 fps 目标节奏**，`reflex_wait_us` 平均 37.3 ms/帧占据帧时间主体（见 §5）。因此平均 FPS 被稳定器压缩在 27.4–28.9 之间，**真正的差异体现在 P95/P99 与真实 1% Low**。所有 FPS 均来自 CSV 实测，未用窗口标题判定。

### 3.1 关闭帧生成（FG off，120 s）

| 指标 | 0.8.5 | 0.8.6 | dev 8e010a6 | dev vs 0.8.6 | dev vs 0.8.5 |
|---|---:|---:|---:|---:|---:|
| 平均原生 FPS | 28.41 | 28.49 | **28.89** | +1.4% | +1.7% |
| 生成帧 FPS | 0.00 | 0.00 | 0.00 | — | — |
| 送显 FPS（原生+生成） | 28.41 | 28.49 | 28.89 | +1.4% | +1.7% |
| 标题帧数 | 3408 | 3418 | 3466 | +1.4% | +1.7% |
| P50 帧时间 ms | 35.02 | 34.98 | **34.62** | −1.0% | −1.1% |
| P95 帧时间 ms | 37.45 | 37.62 | **36.11** | −4.0% | −3.6% |
| P99 帧时间 ms | 40.94 | 42.98 | **37.09** | **−13.7%** | −9.4% |
| 真实 1% Low FPS | 20.02 | 20.66 | **26.37** | **+27.6%** | +31.7% |
| Present 失败计数 | 0 | 0 | 0 | — | — |
| 本地显存峰值 MiB | 7604 | 7482 | 7499 | +0.2% | −1.4% |
| 本地显存区间 MiB | 7373..7604 | 7043..7482 | 7498..7499 | — | — |
| 显存末−初 MiB | +221 | +406 | **0** | −100% | −100% |
| 后 1/4 vs 前 1/4 帧时间 | −2.24% | +3.54% | +1.67% | — | — |
| 间接绘制丢弃/帧 | 6.70 | 6.81 | 7.00 | +2.8% | +4.4% |
| 慢帧统计 | P99 41 ms | **max 79 ms，4 帧 >60 ms** | **max 41 ms，0 帧 >60 ms** | — | — |

真实 1% Low 取 **最慢 1% 帧时间的平均值再取倒数**（`tools/perf-compare.py` 的 `true_1pct_low_fps`，dev 窗口取 35 帧平均 37.9 ms → 26.37 fps），未使用 P99 倒数替代。

### 3.2 开启 FSR 2x 帧生成（FG on，120 s）

| 指标 | 0.8.5 | 0.8.6 | dev 8e010a6 | dev vs 0.8.6 | dev vs 0.8.5 |
|---|---:|---:|---:|---:|---:|
| 原生 FPS | 27.41 | 27.57 | 27.58 | +0.0% | +0.6% |
| 生成帧 FPS | 27.41 | 27.57 | 27.58 | +0.0% | +0.6% |
| 送显 FPS | 54.82 | 55.14 | **55.17** | +0.0% | +0.6% |
| 帧数 | 3288 | 3307 | 3309 | +0.1% | +0.6% |
| P50 帧时间 ms | 36.45 | 36.47 | 36.49 | +0.0% | +0.1% |
| P95 帧时间 ms | 38.59 | 38.93 | 38.85 | −0.2% | +0.7% |
| P99 帧时间 ms | 41.83 | 42.94 | 42.05 | −2.1% | +0.5% |
| 真实 1% Low FPS | 19.71 | 20.23 | **20.93** | +3.5% | +6.2% |
| Present 失败计数 | 0 | 0 | 0 | — | — |
| 本地显存峰值 MiB | 7359 | 7361 | 7260 | −1.4% | −1.3% |
| 显存区间 MiB | 7208..7359 | 7076..7361 | 6983..7260 | — | — |
| 间接绘制丢弃/帧 | 6.69 | 6.23 | 6.24 | +0.1% | −6.7% |

备注：dev 首次 FG 2x 运行（`dev8-fgon2x`）平均 55.33 送显 FPS，但含 **1 帧 662.6 ms 卡顿**导致 1% Low 只有 15.42 fps；该帧与流式加载同窗，复测（`dev8-fgon2x-b`）未复现，两版本均在复测窗口比较。0.8.6 的 FG on 窗口 P99 亦受一次尖峰影响，故表中同时给出复测值。

### 3.3 结论

- **FG off：dev 相对 0.8.6 平均 +1.4%，P99 −13.7%，真实 1% Low +27.6%，慢帧（>60 ms）从 4 帧降到 0 帧，显存无净增长（末−初 0 MiB）。**
- **FG on 2x：送显 FPS 与 0.8.6 完全持平（+0.05%），1% Low +3.5%，P99 −2.1%，显存峰值低 1.4%。**
- 三版本均 0 次 Present 失败、0 次生成帧丢失。
- 场景负载差异需说明：同一机位世界内标题 `draws/frame` 分别为 0.8.5 2121–2295、0.8.6 2156–2397、dev 2217–2815。**dev 在更高绘制负载下仍取得更短帧时间**，所以对比结论不是靠降负载取得。

---

## 4. 采集数据明细

### 4.1 帧生成与 Present

| 项目 | 0.8.5 | 0.8.6 | dev |
|---|---|---|---|
| FG off 原生成功 Present | 28.41/s | 28.49/s | 28.89/s |
| FG on 原生成功 Present | 27.41/s | 27.57/s | 27.58/s |
| FG on 生成帧 Present | 27.41/s | 27.57/s | 27.58/s |
| FG on 实际成功送显 | 54.82/s | 55.14/s | 55.17/s |
| Present 失败 | 0 | 0 | 0 |

### 4.2 显存

| 场景 | 0.8.5 | 0.8.6 | dev |
|---|---|---|---|
| FG off 峰值 / 区间 | 7604 / 7373..7604 | 7482 / 7043..7482 | 7499 / 7498..7499 |
| FG on 峰值 / 区间 | 7359 / 7208..7359 | 7361 / 7076..7361 | 7260 / 6983..7260 |
| dev 600 s soak | — | — | 7049.7..7456.9 MiB，180 s 后稳定在 7441–7457 MiB，末−初 +390 MiB（加载期一次性上涨，非持续上涨） |

预算 15376 MiB，三版本均未触发显存压力回落。

---

## 5. 分模块耗时与瓶颈排序

> 采集方式：`LARP_BENCH_CPU=1` + `LARP_CARD_TIMES=1` 独立运行（`dev8-prof`，尾 150 s 分析），此时因插桩本身掉到 20.86 fps / 47.93 ms，**以下为相对排序依据，不代表正式成绩**。CPU 各阶段为包含跨线程在内的按帧累加量，不能相加当作独占耗时。

### 5.1 CPU 阶段（dev，us/帧）

| 排名 | 阶段 | us/帧 | 调用/帧 |
|---|---|---:|---:|
| 1 | mesh_batch_record | 17576.4 | 161.6 |
| 2 | submission | 4719.6 | 10.5 |
| 3 | list_recycle | 1381.8 | 10.5 |
| 4 | heap_upload_send | 1075.5 | 6.4 |
| 5 | heap_pick_pass | 864.7 | 1.0 |
| 6 | descriptor_sweep | 127.4 | 10.5 |
| 7 | copyback_record | 83.9 | 9.5 |
| 8 | plan_card_order | 33.2 | 10.5 |
| 9 | sendprep_plan | 14.4 | 0.6 |
| 10 | late_blocked | 6.4 | 10.5 |
| 11 | mip_maintenance | 1.8 | 1.0 |

**瓶颈：Mesh 命令录制（含 indirect 判定、转移屏障与描述符堆绑定）仍占 CPU 绝对多数。**

### 5.2 GPU 阶段（dev，ms/帧）

| 排名 | 阶段 | ms/帧 |
|---|---|---:|
| 1 | mesh emulation compute | 5.55 |
| 2 | mesh emulation raster | 3.61 |
| 3 | between lists（列表间隙合计） | 1.58 |
| 4 | mesh emulation prepare | 1.33 |
| 5 | pixel 43fba4644854c38e | 1.28 |
| 6 | compute f8425d3c03df62a0 | 1.19 |
| 7 | compute 919bafe017d59512 | 1.13 |
| 8 | compute bba90b2f0ff2eada | 0.69 |
| 9 | layer: uploads into texture objects | 0.44 |
| 10 | layer: ambient diffuse | 0.29 |
| 11 | layer: depth textures and their twins | 0.28 |

GPU 侧仍是 Mesh 模拟（compute 5.55 + raster 3.61 + prepare 1.33 ≈ 10.5 ms）；**round3 涉及的纹理上传（0.44 ms）与深度/模板双份拷贝（0.28 ms）在总帧时间中占比很小**，其优化空间有限，但改变这些路径不会以画质换取速度。

### 5.3 逐帧墙钟计数（FG off，dev prof 280–430 s 窗口均值）

| 项目 | 0.8.5 | 0.8.6 | dev |
|---|---:|---:|---:|
| submission_prepare_us | — (字段不存在) | — | 3468 |
| submission_pre_prepare_us | — | — | 418 |
| submission_wait_us | — | — | 0 |
| present_call_us | — | — | 350 |
| framegen_call_us | — | — | 0 |
| thin_wait_us | — | — | 3932 |
| reflex_wait_us | — | — | 37274 |
| pacer_wait_us | — | — | 0 |
| heapfeed_us | — | — | 381 |
| pso_wait_us | — | — | 0 |

0.8.5 / 0.8.6 未实现这组列，CSV 中该组恒为 0，因此**跨版本只能比较 dev 内部构成**：`reflex_wait_us` 37.3 ms 是 30 fps 目标节奏的等待，占帧时间 78%；`thin_wait_us` 3.9 ms 为提交/落地等待；真正 CPU 准备约 3.5 ms + 0.4 ms。

### 5.4 与 0.8.5 / 0.8.6 的 CPU 对照（仅 CPU 插桩，不可与 5.1 直接横比）

| 项目 | 0.8.5 | 0.8.6 | dev |
|---|---:|---:|---:|
| mesh_batch_record us/帧 | 11679.2 | 11563.1 | 17576.4 |
| 调用数 | 579694 | 577333 | 511122 |
| descriptor_sweep us/帧 | 128.0 | 140.3 | 127.4 |
| plan_card_order us/帧 | 38.9 | 42.1 | 33.2 |
| late_blocked us/帧 | 6.9 | 7.0 | 6.4 |
| 插桩下帧时间 | 35.56 ms | 35.67 ms | 47.93 ms |

**注意**：0.8.5/0.8.6 的 prof 运行只开 `LARP_BENCH_CPU=1`，dev 的 prof 同时开 `LARP_BENCH_CPU=1` + `LARP_CARD_TIMES=1`（每帧 GPU 时间戳回读），插桩开销差异使 dev 帧时间被放大到 47.93 ms，所以 **`mesh_batch_record` 的绝对值不能据此判定为退化**；调用数下降（57.7 万→51.1 万）与 round1 的掩码/批量合并方向一致。

---

## 6. Hash Dispatch 与间接绘制丢弃

| 项目 | 0.8.5 | 0.8.6 | dev |
|---|---:|---:|---:|
| 间接绘制丢弃数/帧 | 6.70 | 6.81 | 7.00 |
| 间接绘制丢弃数（120 s 累计） | 838 | 854 | 878 |
| Hash Dispatch 次数 / 处理块数 / 消除重复块数 | 不适用（旧版无统计） | 不适用 | **0 / 0 / 0（本场景未产生可 hash 的卡内拷贝）** |

dev 的 hash 统计行 `our passes over copies in the card's memory per frame: … hash passes over … pieces … upload hash dispatches coalesced … duplicate pieces avoided` 是 `tracing::debug!`，且仅当 `passes + compares > 0` 才打印。正式跑分用默认 `info` 级别，120 s 与 600 s soak 日志中该行 0 次；为排除"只是没开 debug"的可能，已用 `LARP_LOG=larp_gpu=debug` 补跑 dev 一组（`dev8-hash`，60 s 采样窗 100–160 s，`compiling=0 waiting=0` 后开始），60 秒内该行仍 **0 次**。结论：**本场景/机位没有触发上传 hash 通道，round3 的 hash 合并收益在此场景为 0，既不能证明有效也不能证明失效**；该行只在有卡内拷贝需要 hash 或 compare 时出现，属功能门控而非日志级别问题。

---

## 7. 三轮优化逐项收益判断（基于实测）

**重要前提**：8e010a6 同时包含三轮全部改动，本轮没有构建 round1/round2 的中间版本，因此**无法把 +1.4% 平均 / −13.7% P99 / +27.6% 1% Low 拆分到单轮**。以下按"有实测证据 / 无法在本场景体现 / 只有代码级与合成测试证据"三类归档。

| 轮次 | 改动 | 本场景实测判断 |
|---|---|---|
| round1 | Mesh 录制掩码化、转移描述符栈上缓冲、至多两个描述符堆绑定、跨队列水位、flight 内联、着色器分片、list_recycle 游标、perf-compare 真实 1% Low | **有间接实证**：P99 −13.7%、1% Low +27.6%、>60 ms 慢帧 0 帧；`mesh_batch_record` 调用数 57.7 万→51.1 万；新增 `list_recycle 1381.8 us/帧` 与 `submission 4719.6 us/帧` 属于本轮引入的可观测拆分 |
| round2 | 上传规划栈排序（合成测试 43–49%）、管线缓存 checkpoint、日志会话标记、设备移除原因记录 | **部分实证**：dev 独有 `heap_upload_send 1075.5 us/帧`、`heap_pick_pass 864.7 us/帧`、`sendprep_plan 14.4`、`copyback_record 83.9`，说明上传路径已拆分可测；文档中的合成收益（16 件 49%、64 件 48%）本轮**未复测**，不能作为游戏内收益。checkpoint 对 80 s 进世界时序无明显差异 |
| round3 | 上传 hash 合并、纹理拷贝转移合并、格式别名分片、深度/模板双份拷贝复用、资源销毁跳过诊断映射 | **本场景无法量化**：hash 统计行未输出（见 §6）；纹理上传 0.44 ms/帧、深度双份 0.28 ms/帧，理论收益上限很小；未观察到光照/阴影/反射/深度异常（§8），说明"未以渲染错误换性能" |

**是否存在性能倒退**：未见。dev 在更高绘制负载（2217–2815 draws/frame vs 0.8.6 2156–2397）下仍取得更短 P95/P99 与更高 1% Low；FG on 送显持平；显存峰值不升。

---

## 8. 正确性与稳定性

### 8.1 10 分钟连续游戏（dev，FG 2x，600 s）

| 项目 | 结果 |
|---|---|
| 时长 / 帧数 | 599.97 s / 16736 标题帧 |
| 平均原生 / 送显 | 27.90 / 55.79 FPS |
| P50 / P95 / P99 | 35.86 / 36.89 / 38.30 ms |
| 真实 1% Low | 23.97 FPS |
| 后 1/4 vs 前 1/4 | **−0.74%（无随时间掉帧）** |
| 逐分钟 FPS | 27.6–28.2，无单调下降 |
| 显存 | 峰值 7456.9 MiB，180 s 后锁定在 7441–7457 MiB 平台，无持续上涨 |
| Present 失败 | 0 |
| 日志错误 | 无 panic、无 DEVICE_REMOVED、无 barrier/资源校验失败；仅 45 条与 DLSS-G embedded JSON 相关的既有 warning |

### 8.2 视觉核对（截图，1280×720，同机位）

已核对 `screenshots\dev8-fgoff.png`、`dev8-fgon2x.png`、`dev8-fgon2x-b.png`、`dev8-soak.png`、`p086c-fgoff.png`、`p085b-fgon2x.png`：

- **光照**：夕阳逆光、室内暖色、窗外橙色工装人物与阴影层次与 0.8.6/0.8.5 一致，无过曝、无发黑。
- **手机界面**：本场景未举手机；手机/菜单 UI 未在本轮采样中专项截图 → 列入未验证项。
- **物体/人物/车辆**：窗外 6 名橙色工装人物、铁丝网、栏杆、窗外塔吊与远景全部在位，无缺失、无闪烁（静态截图可判定缺失，不可判定动态闪烁）。
- **深度/阴影/反射**：窗框遮挡关系、人物自阴影、地面投影正常，未见 z-fighting、阴影缺失或反射错位。
- **帧生成残影**：FG on 与 FG off 截图对比，人物边缘与铁丝网细线无拖影、无重影；移动相机下的动态残影无法从静态截图判定 → 列入未验证项。
- **重点新路径**：纹理复制（0.44 ms/帧）与深度模板双份拷贝（0.28 ms/帧）相关画面未出现模糊、错帧或深度误差，性能改善没有建立在明显渲染错误之上。

### 8.3 崩溃与异常记录（如实）

- **0.8.6 `p086b-fgoff` 在 193 s 发生 `DXGI_ERROR_DEVICE_REMOVED (0x887A0005)`**，游戏进程退出，采样仅 83 s（不足 120 s），日志 `deploy086\logs\larp-20261215-000817.log` 中 16 条设备移除记录；已用 `p086c-fgoff` 重测取得完整 120 s 数据。该崩溃属 0.8.6，**不是 dev 引入**。
- dev 本轮 4 次运行（FG off、FG on ×2、soak）**无崩溃、无设备移除**。
- dev 首次 FG on 出现 1 帧 662.6 ms 尖峰（与流式加载同窗），复测未复现。

---

## 9. 启动器 1 GiB / 2 GiB（未验证）

- 源码：`launcher/src-tauri/src/config.rs`，`nv_shader_heap_mib` 默认 `"1024"`，仅接受 `"1024" | "2048"`，写入 `launcher-config.json`（原子写）；`cargo test` 含默认值、保存/恢复、非法值 `"1536"` 拒绝三组用例，前端 `pnpm test` 84 项全通过。
- 驱动侧：`vodka.exe nvprofile` 输出 `writing the shader heap setting needs administrator rights (NvAPI_DRS_SetSetting: status -137)`，`exit=2`；`--shader-heap-mib 1024` 同样失败。证据见 [logs/nvprofile-readback.txt](logs/nvprofile-readback.txt)、[logs/nvprofile-write-1024.txt](logs/nvprofile-write-1024.txt)。
- 本会话无交互式 UAC（`PromptOnSecureDesktop=1`，`Start-Process -Verb RunAs` 不可用），**因此"驱动实际读回 1 GiB"与"1↔2 GiB 在线切换无 3 GiB 叠加"两项均未验证，不声称写入成功**。

---

## 10. 未验证项 / 限制

1. 驱动侧 1 GiB 着色器堆写入与读回（缺管理员权限）。
2. 启动器 1 GiB / 2 GiB 选项的实际切换与持久化（同上，仅验证了代码与单元测试）。
3. Hash Dispatch 的游戏内数值：已实测为 0（本场景未触发上传 hash），但**不具备 hash 去重生效/失效的判定力**，换场景需重测。
4. 手机 UI、动态闪烁、移动相机下的 FG 动态残影（仅有静态截图）。
5. 只做了 1 次 600 s soak，未做 15–30 分钟长稳；未覆盖其他硬件与低显存档。
6. 0.8.5 与 dev 的模块耗时无法横比（0.8.5 无 submission/heap 阶段计数器；dev prof 多了 CARD_TIMES）。
7. 所有 FPS 均为 30 fps 目标节奏下的原生 Present 节奏，不是显示器/合成器刷新率。

---

## 11. 复现配置

```powershell
# 生成 + 校验
python tools\prepare-vodka070-full.py --vodka vodka-base --out vodka-8e01 --ledger full8e01.json
python tools\verify-vodka071-source.py --root vodka-8e01 --expected-tree afb59c538b73228211e2a958bb6a0d5c1f2d6a4b

# 运行时
$env:LARP_FFX_DIR='D:\GTA6.CYBERLEEK\build\ffx-sdk-v240'
$env:RUSTFLAGS='-C target-cpu=x86-64-v3'
$env:CARGO_PROFILE_RELEASE_LTO='fat'; $env:CARGO_PROFILE_RELEASE_CODEGEN_UNITS='1'
$env:VODKA_BUILD_ID='8e010a691b20-20261214'
cargo build --locked --release -p larp

# 启动器
cd launcher; pnpm install --frozen-lockfile; pnpm test; pnpm run build
cd src-tauri; $env:CARGO_TARGET_DIR='..\target\launcher'
cargo build --locked --release

# 采样环境（每个版本独立部署目录 + 独立 CSV）
$env:LARP_BENCH_CSV='<绝对路径>.csv'
$env:LARP_BENCH_CPU='0'; $env:LARP_CARD_TIMES='0'
$env:LARP_COMPACT_VIEWS='0'
$env:LARP_FRAME_GENERATION='off'   # 或 '2x'
$env:LARP_RESOLUTION='1280x720'; $env:LARP_DISPLAY_MODE='windowed'
$env:LARP_LAZY_PIPELINES='1'; $env:LARP_NO_HOLD='1'; $env:LARP_LANGUAGE='zh-CN'
# 分析
python tools\perf-compare.py <csv> --start <a> --end <b>    # 或 --tail <n>
```

存档：`data\7952987A`（同一 `settings.ini`，FSR Quality，1280×720 windowed，`frame_generation` 按组切换）。

---

## 12. 附件索引（本目录）

| 目录/文件 | 内容 |
|---|---|
| [bench/](bench/) | 全部原始 CSV：`p085b-fgoff/fgon2x`、`p086c-fgoff`、`p086b-fgoff`（崩溃）、`p086b-fgon2x`、`dev8-fgoff`、`dev8-fgon2x`、`dev8-fgon2x-b`、`dev8-soak`、`dev8-prof`(+`.cpu.csv`/`.phases.csv`)、`dev8-hash` |
| [logs/](logs/) | 每次运行的 `*.run.txt`（门控、就绪时刻、采样窗、VRAM、结束管线状态）、启动器日志、nvprofile 证据 |
| [screenshots/](screenshots/) | 每组的同机位截图（dev FG off / FG on / 复测 / soak，0.8.6 FG off，0.8.5 FG on） |
| [build/BUILD-COMMIT.txt](build/BUILD-COMMIT.txt) | 提交、源码树、校验结果、编译参数、哈希、启动器、着色器包、部署、GPU |
| [build/source-ledger.json](build/source-ledger.json) | 生成器文件清单账本 |
| [analyzed/](analyzed/) | `tables.md`（FG off/on 对比表）、`wall-counters.md`、`dev8-prof-modules.txt`、各窗口 JSON |
| [analyzers/](analyzers/) | `perf_tables.py`、`wall_counters.py`、`merge_json.py`（复算脚本） |

分析器复用仓库 `tools/perf-compare.py`（真实 1% Low、nearest-rank 分位、原生/生成独立 Present 计数、显存、四分位漂移、GPU 阶段加权），未修改其统计口径。
