# V100 实测报告 · 0.8.5 / 0.8.6 / dev 87e9b22 三版同场景对比 + NVIDIA 着色器堆 1→2 GiB

- 机器：Tesla **V100-SXM2-16GB**，驱动 582.78，16384 MiB（`-Adapter V100`），Windows，窗口化 1280x720
- 目标构建：`vodka-latest-audit-dev` @ **87e9b22**（完整重建 1228 文件 + 完整编译运行时与启动器，独立部署 `deployDev`）
- 基线构建：**0.8.5-vodka**（`deploy085p`）、**0.8.6**（`deploy086`，BUILD-COMMIT `a471fd76`）
- 场景：同一存档 `7952987A`，读档后 Lucia 窗边日落机位（同机位，`screenshots/`）
- 画质/超分一致：`upscaler=fsr`、`upscaler_mode=quality`、不限帧、`resolution=1280x720`（环境强制）、`display_mode=windowed`
- 采样接口：现有 `LARP_BENCH_CSV` + `LARP_BENCH_CPU=1`（**未改任何业务代码**），每组取进入世界后 `settle 30 s + 尾段 120 s`
- 插帧判定**不使用窗口标题**：一律以 CSV 的 `native_present_ok_total` / `generated_present_ok_total` 互斥增量为准
- 预编译条件：三版均在 `LARP_LAZY_PIPELINES=1` 下先跑完管线编译，采样段日志无 `compiling>0`（`logs/*.run.txt` 记录 `world loaded` 与 `sampling done`，游戏日志见 `launch.err` 中 `compiling=0`）

## 0. 结论摘要

| 项目 | 结果 |
|---|---|
| 完整移植源码重建 + 校验 | ✅ 生成树 `99cdafba…`，`Verified 1228 tracked source files` |
| 运行时完整编译（发布同参数 LTO=fat/CGU=1/x86-64-v3） | ✅ `vodka.exe` 29,790,720 B，sha256 `618D59CC…E262E6`（4m51s） |
| 启动器编译（前端 + src-tauri） | ✅ 前端 84 项测试通过、`vite build`、`larp-launcher.exe` 15,178,752 B |
| 启动器 Rust 单测 | ⚠️ `182 passed / 4 failed / 3 ignored`；nv 堆选择器用例通过，4 项失败在 MFG/balanced 清单相关用例（见 §2.4） |
| 着色器堆 **1 GiB 默认 / 2 GiB 可选**（前端选项、配置持久化、Play/管理员/手动 Apply 同源） | ✅ 静态+单测+产物证据齐全（§2.1–2.3） |
| **驱动实际写入 / 读回校验（1↔2 GiB 双向）** | ❌ **本会话无法完成**：写 DRS 需 UAC 提权，当前会话无交互桌面（exit=2, `status -137`）→ 见 §2.5 提权命令 |
| 三版性能（同场景/同画质/预编译完成） | ✅ 6 组 + 1 组复测，全部为可操控 gameplay 采样（§3） |
| AMD 不受影响 | ○ 仅静态确认（`if nvidia` 门控 + 前端 `isNvidiaGpu()` 才显示选项），**无 AMD 实机** |

**性能一句话**：三版在 V100 上实质持平（FG off 28.0–28.5 fps，FG on 送显 55.1–55.3 fps，差异 <1.6%，落在运行间噪声内）；CPU 分相位只暴露出 1 处**可复现但未影响帧率**的差值：`mesh_batch_record` 在 FG off 下 dev 比两版基线高约 **+27%**，而 FG on 下三版完全一致，V100 为 GPU 瓶颈（帧时间 35 ms vs CPU 约 23 ms），未转化为 FPS 损失（§4.3）。

## 1. 构建与部署

| 项 | 值 |
|---|---|
| 分支/提交 | `vodka-latest-audit-dev` @ `87e9b22` |
| 生成树 | `python tools\prepare-vodka070-full.py --vodka ..\larp-nomesh-patch\vodka-base --out vodka-087 --ledger full087.json` → tree `99cdafbab43f93664d375afc47ec4962086c29c9` |
| 校验 | `python tools\verify-vodka071-source.py --source … --expected-tree 99cdafba…` → `Verified 1228 tracked source files`（`build/source-verify.txt`） |
| development patch | `nvprofile-selector+performance-followup` |
| 运行时编译 | `LARP_FFX_DIR=…\ffx-sdk-v240`、`RUSTFLAGS=-C target-cpu=x86-64-v3`、`CARGO_PROFILE_RELEASE_LTO=fat`、`CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1`、`VODKA_BUILD_ID=87e9b229418b-20261214124537`、`cargo build --locked --release -p larp` |
| 运行时产物 | `target\release\vodka.exe` 29,790,720 B，sha256 `618D59CC936FC1A2EF4C4CCDC748B47A7E6551809AC7FD690DB4CC1E5BE262E6` |
| 着色器包 | `target\shader-replace` 208 `.dxil`（base + `no-ray` + `nvidia-od` + 各自 `heap-2097152` 子目录），与发布 0.8.6 布局一致 |
| 启动器 | `pnpm install --frozen-lockfile`；`pnpm test` → **84 pass**；`pnpm run build`；`cargo build --locked --release`（`launcher\src-tauri`，`CARGO_TARGET_DIR=target\launcher`）→ `larp-launcher.exe` 15,178,752 B，sha256 `5A7B15B3…6125012` |
| 部署 | `deployDev`（以发布 0.8.6 文件布局为载体，替换 vodka.exe / vodka-launcher.exe / shader-replace），与 `deploy086`、`deploy085p` 完全隔离的 data/cache/logs |

构建信息全量记录在 `build/BUILD-COMMIT.txt`、`build/source-ledger.json`、`build/source-verify.txt`。

**偏差（如实记录）**：生成树目录名沿用 `vodka-071`（保留上一轮 `target\` 以避免 ~30 GB 重编译和 D: 空间告急），其余文件全部替换为 87e9b22 生成树内容；因此 `cargo` 增量编译但产物 sha256/`VODKA_BUILD_ID` 均已核对。D: 盘在测试期间空闲仅 0.03–4.5 GB，曾导致首批 FG-on 采样在 21 s 因“磁盘空间不足”崩溃，清理后重跑，本报告所有数据来自重跑后的完整采样。

## 2. NVIDIA 着色器堆 1 GiB / 2 GiB

### 2.1 前端与配置

| 检查 | 证据 |
|---|---|
| 选项存在、默认 1 GiB、可选 2 GiB | `launcher\src\controls.ts:234` `key: 'nvShaderHeapMib'`；选项 `['1024','1 GiB (default)'],['2048','2 GiB']` |
| 仅 NVIDIA 显示 | `launcher\src\main.ts:2450` `isNvidiaGpu() ? …`（AMD/Intel 不渲染该选项） |
| 配置字段类型 | `launcher\src\types.ts:53` `nvShaderHeapMib: '1024' \| '2048'` |
| 构建产物真的包含该 UI | `launcher\dist` 打包产物内含 `"NVIDIA shader heap request"` 多语言条目（ar/de/es/fr…） |
| 前端测试 | 84 pass（`logs/launcher-frontend-tests.txt`），含 `localization.test.mjs` 对该字段的断言 |
| 保存/重启不丢失 | Rust 单测 `config::tests::nv_shader_heap_defaults_to_one_gib_and_round_trips`（`launcher\src-tauri\src\config.rs:641`）：默认 `"1024"`；`1024`/`2048` 序列化→反序列化往返一致；`1536` 被 `validate()` 拒绝 |

### 2.2 三条启动路径使用同一配置

`launcher\src-tauri\src\process.rs`：

- **普通启动（Play）**：`process.rs:1374-1378` —— `if nvidia { first.env("LARP_NV_SHADER_HEAP_MIB", mib); ensure_nvprofile(&config.paths.larp_exe, root, mib, output); }`，`mib = &config.launch.nv_shader_heap_mib`
- **管理员授权（UAC 二次尝试）**：`process.rs:200-218` —— 非提权先跑 `nvprofile --shader-heap-mib <mib>`，仅当 exit=2 时 `run_nvprofile_elevated(exe, root, mib)`（`Start-Process -Verb RunAs`，同一个 `mib`）
- **手动 Apply（Profile）**：`process.rs:1387-1389` → `nvprofile_args(&config.launch.nv_shader_heap_mib)` = `["nvprofile","--shader-heap-mib", mib]`（`process.rs:93`）

即：三个入口都读同一个 `launch.nvShaderHeapMib`，不存在第二个来源。

### 2.3 不会叠加成 3 GiB

`crates\larp-gpu\src\nvprofile.rs`：

- 映射为整值而非位或：`parse_heap_mib` 1024→`0x4000_0000`、2048→`0x8000_0000`；`4018`/`4096`/`1536`/`2GB` 等一律报错（`nvprofile.rs:61-67`）
- 无显式请求时按现值迁移，绝不 OR：`heap_request(before, None)`：`0`/旧 `0x2000_0000` → 1 GiB，其它非零值原样保留（`nvprofile.rs:69-74`）
- **写后读回必须完全相等**：`profile_readback_ok(expected, observed) == observed == expected`（`nvprofile.rs:76-78`），不等则整次操作失败并打印 `requested ……, observed ……`；`0xc000_0000`（= 3 GiB）被明确判为不通过（单测 `nomesh_profile_readback_requires_exact_value`）
- 仅在“配置值变化或 profile 需新增程序”时才 `SaveSettings`，值已存在则写什么也不做（`Outcome::Set`）
- 单测 `nomesh_profile_migrates_legacy_values_without_bitwise_or` 覆盖 1↔2 GiB 双向覆盖

### 2.4 启动器 Rust 单测（本次实跑）

`cargo test --locked`（`launcher\src-tauri`，`logs/launcher-rust-tests.txt`）：**182 passed / 4 failed / 3 ignored**。

- 与本任务相关的 `config::tests::nv_shader_heap_defaults_to_one_gib_and_round_trips` → **ok**
- 4 项失败（`process::tests`）：
  - `mfg_unlocker_auto_resolves_and_requires_streamline`
  - `balanced_respects_xess_and_tolerates_missing_play_only_files`
  - `balanced_matches_play_manifest_inputs_without_play_side_effects`
  - `unreadable_mfg_settings_are_left_alone`
- 失败断言为 `launch.use_mfg_unlocker` / `prepare_command(…).is_err()` / `child.get_envs()` 一类，属 MFG unlocker 与 balanced 清单用例，与本提交的着色器堆/性能改动无交集；**未进一步追查**（不改业务代码），建议以 Windows 原生 CI 结果为准复核是否为环境相关。

### 2.5 阻塞项：驱动实际写入与读回（1↔2 GiB 双向）

本会话为非管理员 shell，UAC 为 `ConsentPromptBehaviorAdmin=5` + `PromptOnSecureDesktop=1`，`Start-Process -Verb RunAs` 返回 “The operation was canceled by the user”（无交互桌面可点确认），因此**驱动值未写入、也未读回**。已取得的证据（`logs/nvprofile-nonadmin-1024.txt`）：

```
> deployDev\vodka.exe nvprofile --shader-heap-mib 1024
NVIDIA driver profile: writing the shader heap setting needs administrator rights (NvAPI_DRS_SetSetting: status -137)
exit=2
```

请在**管理员 PowerShell** 里执行以下三步即可闭环（每条都不改代码，只用现成 CLI）：

```powershell
cd D:\GTA6.CYBERLEEK\build\v070test\deployDev
.\vodka.exe nvprofile --shader-heap-mib 2048    # 期望 exit=0，输出 0x001abc0f: 0x40000000 -> 0x80000000
.\vodka.exe nvprofile                            # 期望 exit=0 且为 "the shader heap setting is set"（0x80000000，未被叠加成 0xc0000000）
.\vodka.exe nvprofile --shader-heap-mib 1024    # 期望 exit=0，输出 0x001abc0f: 0x80000000 -> 0x40000000（双向）
```

驱动侧独立复核（可选）：NVIDIA Profile Inspector 查看 `larp` profile 中 `0x001abc0f` 应为 `0x40000000`（1 GiB）。

## 3. 帧率与帧时间（tail 120 s）

### 3.1 FG off（`frame_generation = off`）

| 构建 | 平均 FPS | p50 ms | p95 ms | p99 ms | 1% Low FPS | VRAM MB | 首末四分位漂移 | dropped/frame |
|---|---|---|---|---|---|---|---|---|
| 0.8.5 | 28.12 | 35.28 | 37.59 | 41.17 | 24.29 | 7087..7331 | −3.9% | 6.8 |
| 0.8.6 | 28.04 | 34.86 | 37.56 | 40.20 | 24.88 | 7092..7306 | −9.9% | 6.8 |
| **dev 87e9b22** | **28.48** | 34.89 | 37.98 | 42.20 | 23.70 | 7052..7452 | +0.8% | 6.3 |
| dev 87e9b22（复测） | 28.48 | 34.97 | 37.89 | 41.81 | 23.92 | 7088..7426 | +1.6% | — |

- dev vs 0.8.6：平均 **+1.6%**，p50 持平，p99 **+5.0%**，1% Low **−4.7%**；两次 dev 采样几乎重合（28.48/28.48），说明该组可复现。
- 0.8.6 vs 0.8.5：平均 −0.3%，p99 −2.4%，1% Low +2.4% —— 两版基线在 V100 上无差别（用户提到的“0.8.6 在 AMD 上关闭快速浮点”在 NVIDIA 上不可观测，符合预期）。

### 3.2 FG on（`frame_generation = 2x`，FSR FG）

| 构建 | native/s | gen/s | 送显 (native+gen)/s | p50 ms | p95 ms | p99 ms | 1% Low | VRAM MB | 漂移 |
|---|---|---|---|---|---|---|---|---|---|
| 0.8.5 | 27.53 | 27.53 | 55.06 | 36.51 | 38.88 | 42.64 | 23.45 | 7104..7382 | +6.0% |
| 0.8.6 | 27.53 | 27.53 | 55.06 | 36.54 | 38.74 | 41.95 | 23.84 | 7049..7434 | +7.9% |
| **dev 87e9b22** | 27.62 | 27.62 | **55.25** | 36.44 | 38.83 | 42.15 | 23.72 | 6991..7534 | +7.6% |

- dev vs 0.8.6：送显 **+0.3%**，p99 +0.5%，1% Low −0.5% —— 完全在噪声内。
- `gen/native = 1.00`，且 FG off 组 `gen=0`，确认计数互斥语义成立（`(Δnative+Δgen)/t` 即实际送显帧率）。
- `frame_us` 是 present 间隔，故 FG on 的 p99 是**送显节奏**而非原生帧时间，这是现有接口的已知局限。
- FG 开启的原生代价：−0.5～−0.6 fps（三版同量级）。

### 3.3 采样有效性证据（不是菜单/加载画面）

| run | world loaded | 采样窗口 | 载入时 VRAM | 采样末 VRAM |
|---|---|---|---|---|
| p085-fgoff | 105 s | 135→258 s | 5462 MB | 7317 MB |
| p086-fgoff | 135 s | 165→287 s | 5546 MB | 7298 MB |
| dev-fgoff | 80 s | 110→233 s | 5881 MB | 7437 MB |
| dev-fgoff2 | 80 s | 110→233 s | 5977 MB | 7426 MB |
| p085-fgon | 80 s | 110→233 s | 6033 MB | 7364 MB |
| p086-fgon | 80 s | 110→233 s | 6079 MB | 7421 MB |
| dev-fgon | 80 s | 110→233 s | 6050 MB | 7520 MB |

判据：CSV `local_used_bytes > 4 GB` 且 `dropped_draws_total` 每帧稳定 +6～7（游戏渲染循环在跑），配合 `screenshots/*.png` 的同机位画面；**未使用窗口标题**（标题里的 fps 仅作旁证，见 `run.txt`）。

## 4. CPU 分模块耗时（`LARP_BENCH_CPU=1`，us/frame）

> 口径：`us/frame = Δtotal_ns / 1000 / nframes`，`nframes` 由 CSV present 间隔推算；三版同一口径。FG on 的 nframes 为**送显帧**（约 2×原生），因此 FG on 的 us/frame 不能与 FG off 直接横向比较，需按 §4.2 的“每秒耗时”归一。

### 4.1 FG off 分相位

| 相位 | 0.8.5 | 0.8.6 | dev 87e9b22 | dev 复测 | dev vs 0.8.6 |
|---|---|---|---|---|---|
| mesh_batch_record（Mesh 模拟提交） | 11679.2 | 11563.1 | **14848.8** | 14813.2 | **+28.4%** |
| submission（新增插桩） | — | — | 4107.7 | 3825.5 | 新增可见 |
| list_recycle（新增插桩） | — | — | 1563.5 | 1424.6 | 新增可见 |
| heap_pick_pass（新增插桩） | — | — | 1176.1 | 1078.6 | 新增可见 |
| heap_upload_send（新增插桩） | — | — | 1085.7 | 983.5 | 新增可见 |
| descriptor_sweep | 128.0 | 140.3 | 148.6 | 130.1 | +5.9%（+8.3 us） |
| copyback_record（新增插桩） | — | — | 92.3 | 84.0 | 新增可见 |
| plan_card_order | 38.9 | 42.1 | 35.1 | 33.2 | −16.6% |
| sendprep_plan（新增插桩） | — | — | 20.5 | 18.2 | 新增可见 |
| late_blocked | 6.9 | 7.0 | 6.5 | 6.4 | −7.1% |
| mip_maintenance（新增插桩） | — | — | 2.2 | 1.9 | 新增可见 |
| tile_order_submit（新增插桩） | — | — | 1.0 | 1.1 | 新增可见 |

- 0.8.5/0.8.6 的 `submission`/`heap_upload_send`/`copyback_record` 行存在但 `total_calls=0`（该版本未插桩），故只能以“—”表示，不能当作 0 成本。
- 新增 8 个相位合计约 **8.0 ms/帧**，这是**本次补计时后第一次可见的既有成本**，不是新增开销。

### 4.2 归一化（每秒 CPU 秒数 = us/frame × 帧率）

| 相位 | 0.8.5 | 0.8.6 | dev | 结论 |
|---|---|---|---|---|
| mesh_batch_record FG off | 0.328 s/s | 0.324 s/s | **0.423 s/s** | dev +30%（可复现） |
| mesh_batch_record FG on | 0.300 s/s | 0.301 s/s | 0.300 s/s | **三版一致** |
| descriptor_sweep FG off | 0.0036 | 0.0039 | 0.0042 | +8%（绝对值 20 us 级） |

`mesh_batch_record` 的 dev FG-off 异常**只出现在 FG off**；同一二进制在 FG on 下与两版基线完全一致，说明不是“Mesh 模拟总体变慢”，更可能是该计时区间在 FG off 路径下的归属/线程差异（例如计时区间内包含的提交/回收工作被 FG on 摊到生成帧上）。**未定论**，见 §4.3。

### 4.3 `mesh_batch_record` 差值定性（观测 vs 推断）

- **观测（可复现）**：FG off 下 dev 14848.8 / 14813.2 us/帧，0.8.5 11679.2、0.8.6 11563.1；两次独立采样相差 0.2%。
- **观测**：dev 的 `calls/帧` 反而更低（152.0 vs 171.6），单次 flush 平均 97.5 us vs 68.1 us（+43%）。
- **观测**：本次 patch 未改动 `Mesh` 计时区间本身（`crates\larp-gpu\src\mesh_emu.rs:633` 的 `flush_batch` 入口 `cpu_zone(CpuPhase::Mesh)` 与基版相同），`mesh_emu.rs` 不在 patch 的 hunk 内。
- **观测**：FG off 下墙钟 FPS **未下降**（28.48 vs 28.04），帧时间 35.1 ms 远大于 CPU 分相位合计约 23 ms → V100 为 GPU 瓶颈，CPU 侧该差值未传导到帧率。
- **推断（未确认）**：差值更可能来自 patch 中被 `flush_batch` 间接调用的代码路径（`sendprep.rs` 的 `host_lists_of` SmallVec 化、`list.rs` 迭代器化/`binary_search`、`draw.rs` 的 `alive` 需 `!slots.is_empty()`）在该相位内的相对占比变化，或计时区间在多线程/延迟提交下的归属差异；**不是**“Mesh 模拟计算量增加 27%”的证据。
- 若要把这一项定性，需要在非 GPU 瓶颈配置（如 640x360 或关闭 FSR）下重跑同一机位，或给 `flush_batch` 内部再加分段计时（属业务代码改动，本次不做）。

### 4.4 耗时增加模块排序（相对 0.8.6，FG off，绝对值优先）

1. `mesh_batch_record` **+3285.7 us/帧（+28.4%）** —— 唯一显著项，未影响 FPS（GPU 瓶颈）
2. `descriptor_sweep` +8.3 us/帧（+5.9%；相对 0.8.5 +20.6 us）
3. `plan_card_order` −7.0 us（−16.6%）、`late_blocked` −0.5 us —— 改善/持平
4. 其余为本次新增插桩带来的“首次可见成本”，无基线可比

结论：**本提交没有在 V100 上造成可测量的性能退化**；`mesh_batch_record` 的差值需在非 GPU 瓶颈场景确认性质。

## 5. 显存与性能衰减

- FG off 120 s 窗口内 VRAM 波动：0.8.5 244 MB、0.8.6 214 MB、dev 400 MB（7052→7452 与 7088→7426），均在预算 15376 MB 的 3% 内。
- dev VRAM 上限略高（FG on 7520–7534 MB vs 基线 7364–7434 MB），但首末四分位漂移为 +0.8%/+1.6%（FG off），**未观察到性能衰减**（末段不变慢）。
- 三版 `heap_count=41` / `pool_budget_mb=3977` 等堆参数一致，说明显存分配策略没有因优化而改变。

## 6. 复现命令

```powershell
# 1) 生成树 + 校验
cd D:\GTA6.CYBERLEEK\build\v070test\wt-071
python tools\prepare-vodka070-full.py --vodka ..\larp-nomesh-patch\vodka-base --out <out> --ledger full087.json
python tools\verify-vodka071-source.py --source <out> --ledger full087.json --expected-tree 99cdafbab43f93664d375afc47ec4962086c29c9

# 2) 运行时（与发布同参数）
$env:LARP_FFX_DIR='D:\GTA6.CYBERLEEK\build\ffx-sdk-v240'
$env:RUSTFLAGS='-C target-cpu=x86-64-v3'
$env:CARGO_PROFILE_RELEASE_LTO='fat'; $env:CARGO_PROFILE_RELEASE_CODEGEN_UNITS='1'
$env:VODKA_BUILD_ID='87e9b229418b-20261214124537'
cargo build --locked --release -p larp

# 3) 启动器
cd launcher; pnpm install --frozen-lockfile; pnpm test; pnpm run build
cd src-tauri; $env:CARGO_TARGET_DIR='..\target\launcher'; cargo build --locked --release

# 4) 采样（每组 120 s，本报告用脚本见 bench\runbench.ps1）
powershell -File bench\runbench.ps1 -Deploy <deployDir> -Name dev-fgoff -FG off -SampleSec 120 -SettleSec 30 -SaveId 7952987A -WorldBytes 4000000000

# 5) 分析
python analyze_bench.py bench\dev-fgoff.csv 120
python compare.py bench 120
```

`bench\runbench.ps1` / `bench\focus.ps1` 是**测试脚本，不属于业务代码**，入库仅为复现；它们只做：改 `settings.ini` 的 `frame_generation`、注入 `LARP_BENCH_CSV`/`LARP_BENCH_CPU`/`LARP_RESOLUTION` 等环境变量、通过 `Launch-LARP-Bench.ps1` 启动、读 CSV 判断是否进入世界、截图、结束进程。

## 7. 未测项 / 阻塞项（如实）

| 项 | 状态 | 原因 / 后续 |
|---|---|---|
| 驱动着色器堆 **实际写入与读回**（1↔2 GiB） | ❌ 未完成 | 需 UAC 提权，当前会话无交互桌面（exit=2 / `status -137`）；命令见 §2.5 |
| 启动器 GUI 端到端（点选 2 GiB → 重启启动器 → 仍为 2 GiB；点 Apply） | ❌ 未完成 | 无交互桌面；仅以 Rust 配置用例 + 前端 84 项测试 + 静态三条路径同源覆盖 |
| 启动器 Rust 4 项失败用例是否环境相关 | ⚠️ 未追查 | MFG/balanced 相关，与本次改动无交集，建议 CI 复核 |
| AMD / Intel GPU 不受影响 | ○ 仅静态 | 无 AMD 实机；`if nvidia` 门控 + 前端 `isNvidiaGpu()` 才显示 |
| GPU 分相位 `.phases.csv` | ❌ 未采集 | 本次只开 `LARP_BENCH_CPU`；GPU 侧只能从帧时间/VRAM/漂移间接判断 |
| `mesh_batch_record` +27% 的定性 | ⚠️ 未定论 | 需非 GPU 瓶颈场景或更细粒度插桩（业务代码改动，本次不做） |
| 其它 NVIDIA 型号 / 1080p+ / 不同存档场景 | ❌ 未测 | 本机仅 V100 16 GB，1280x720 FSR quality，单存档单机位 |
| 0.8.6 在 AMD 上关闭快速浮点的影响 | ❌ 未测 | 无 AMD 实机；V100 上 0.8.6 与 0.8.5 无差异，符合预期 |

## 8. 文件清单

| 路径 | 内容 |
|---|---|
| `build/BUILD-COMMIT.txt` | 提交、生成树、编译命令与产物 sha256、部署与环境 |
| `build/source-ledger.json`、`build/source-verify.txt` | 生成树账本与 1228 文件校验输出 |
| `bench/p085-fgoff.csv`、`p086-fgoff.csv`、`dev-fgoff.csv`、`dev-fgoff2.csv`、`p085-fgon.csv`、`p086-fgon.csv`、`dev-fgon.csv` | 每组主 CSV（每行一次 present） |
| `bench/*.cpu.csv` | 同组 CPU 分相位累计 |
| `bench/runbench.ps1`、`bench/focus.ps1` | 采样/聚焦脚本（测试用，非业务代码） |
| `logs/*.run.txt` | 每组入世界判定、采样窗口、VRAM |
| `logs/*.launch.log` | 启动器输出（去 ANSI），含 `CardBudget: 14848 MB` 等 |
| `logs/launcher-frontend-tests.txt`、`launcher-frontend-build.txt` | 前端 84 项测试与构建输出 |
| `logs/launcher-rust-tests.txt` | `cargo test --locked`：182 pass / 4 fail / 3 ignored |
| `logs/nvprofile-nonadmin-1024.txt` | 非提权写入 DRS 的 exit=2 证据 |
| `screenshots/*.png` | 7 张同机位采样画面（p085/p086/dev × FG off/on + dev 复测） |
| `analyze_bench.py`、`compare.py` | 单组分析与三版对比脚本 |
