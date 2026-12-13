# V100 实机冒烟测试 — accc1ac（2026-12-13 16:17–16:40）

被测：`vodka-performance-dev` @ `accc1ac61850df3ec8cfcf301d1b126bf85ddedd`（文档提交 `0874737`，按
`docs/v100-accc1ac-smoke-test.md` 执行）

- 源码树：`vodka-integration-accc1ac/`，ledger `full070-accc1ac.json`，source tree `4951147…`
- 构建：`cargo build --locked --release -p larp`，`LARP_FFX_DIR=…\ffx-sdk-v240`，16:13–16:16（3m38s）
- 产物：`vodka.exe` sha256 `FCF7DE5C6E760525066824B29063A97104B29D04A6F1277ECC611EFAF94B0607`，
  shader-replace 94 wide + 8 no-ray
- 部署：独立目录 `deploy3/`（冷缓存首启重建 3765→3885 entries；后续热缓存）
- 设置：1280x720 / windowed / `-Adapter V100 -CardBudget 14848`，`LARP_LAZY_PIPELINES=1`、`LARP_NO_HOLD=1`、
  `LARP_LANGUAGE=zh-CN`

## 结论（一句话）

**崩溃未修复**：3 次进入新场景/读档后 3 次 `0x887A0005` 设备移除（38 s / 86 s / 170 s），且这次
**读档路径同样崩溃**；未能稳定进入可操控开放世界，手机未能测试。

## 1. 阻断问题：GPU 设备移除（3/3）

| # | 路径 | 进入场景时刻 | 设备移除时刻 | 存活 | 崩溃前状态 |
| --- | --- | --- | --- | --- | --- |
| 1 | New Game（确认 START NEW GAME） | 16:25:45 | 16:26:23.996 | 38 s | 29.0 fps，2991 draws/frame |
| 2 | Load Game（Autosave Prologue 1%） | 16:31:18 开始加载 | 16:32:44.686 | 86 s | 26.8 fps，4849 draws/frame |
| 3 | Load Game（同上，随后按 W/A/S/D） | 16:36:48 开始加载 | 16:39:38.056 | 170 s | 29.3 fps，4557 draws/frame，3 条管线在编译，最长帧间隔 173 ms |

统一签名（退出码 `-2005270523`）：

```
ERROR larp_gpu::host: GPU removal reason while landing flights code=0x887a0005
ERROR larp_gpu::host: landing at the removal: 1 flights, oldest first: submissions [xxxxx]
ERROR larp_gpu::host: landing at the removal, submission xxxxx (graphics queue, fence xxxxx),
      list 0 (1 of 32 as they run): pipelines [...]
larp: host GPU failure: host GPU device removed after 1 submissions sent ahead of 1 lists
```

与上次 New Game 33–35 s 崩溃是同一缺陷，但**不是 New Game 专属**：读档后的剧情场景内同样复现，
说明问题位于场景切换 / 首批 32 个 list 提交 + 管线按需编译的并发路径，而不是存档系统。

### 崩溃现场线索

- New Game 崩溃前 2 ms 出现：
  `pipelines: memory floor reached for this preload group, remaining pipelines will load on demand
  tier=2 floor_mb=4096 avail_commit_mb=53512 avail_phys_mb=4055`
  → tier-2 预加载组触发内存下限后转为按需编译，紧接着设备移除
- 读档 run3 崩溃前最后 5 秒：`3 being made`（有管线在编译）、`longest 173.2 ms` 长帧
- 三次都没有 DRED page-fault 详情（`no GPU diagnostics requested`），系统无 TDR 4101 记录
- 场景渲染本身正常：崩溃前画面完整（监狱室内、窗外院子、日落逆光），无花屏/黑块

## 2. 功能性观察

- **New Game / Load Game 菜单**：正常，New Game 确认弹窗、Load 列表（显示
  `(Autosave) Prologue (1%)  12/13/26 14:07`）均可用 —— 上轮“NO SAVED GAMES”问题保持修复
- **暂停菜单**：Esc → Map/Game/Store/Help/Settings 正常打开、切换（截图为证），本轮未因开菜单崩溃
- **光照**：室内暖色荧光灯 + 窗外强逆光（日落、塔楼、操场）渲染正确，人物皮肤/衣料正常，未见漏光、
  过曝或几何缺口（`screenshots/acc-J2.png`）
- **可操控 gameplay**：**未确认**。run3 读到监狱窗边画面（疑似交互点）后按 W/A/S/D，进程随即消失，
  无法证明角色被操控；本轮没有“Move around / Move the camera”这类可操控提示的截图
- **手机**：**未测试**。唯一可用存档是 `(Autosave) Prologue (1%)`（监狱剧情），该场景没有手机入口；
  开放世界路径（New Game）在 38 s 崩溃，无法到达可掏手机的场景
- 性能（剧情场景）：26.8–29.3 fps / 33.4–37.4 ms/frame，4400–4850 draws/frame，无 dropped-without-pipeline

## 3. 证据清单

- `logs/newgame-crash.log` — 16:17 会话，New Game 崩溃（16:26:23）
- `logs/loadgame-crash.log` — 16:27 会话，读档 86 s 崩溃（16:32:44）
- `logs/loadgame-run3-crash.log` — 16:33 会话，读档 170 s 崩溃（16:39:38）
- `logs/cargo-build.log` — 编译日志
- `screenshots/acc-H4-pause.png`、`acc-H5-game.png`、`acc-H6-newgame-confirm.png`、`acc-H7-newgame-start.png`
- `screenshots/acc-I1-gamemenu.png`、`acc-I2-loadlist.png`、`acc-I3-loading.png`、`acc-I4-loaded.png`
- `screenshots/acc-J1-afterload.png`、`acc-J2.png`、`acc-J3.png`
- `build-info.txt`（commit / source tree / exe sha256）、`full070-accc1ac.json`

## 4. 建议排查方向（未改代码）

1. `tier=2` 预加载组在 `avail_phys_mb≈4 GB` 时触发 “memory floor reached” 后立即转 on-demand；
   怀疑此时仍在飞行的 32-list 提交引用了尚未落地的管线/描述符 → 设备移除
2. 场景切换（New Game 初始化、Load 后剧情场景）会一次性提交 32 个 list；上一版曾有
   “UpdateTileMappings 前未等 copy/compute 队列”同类问题，建议检查此处是否也需要队列/围栏同步
3. 崩溃前出现 173 ms 长帧，可复现点可用 `LARP_GPU_DIAGNOSTICS=1`（若存在）抓 DRED page fault 确认
   是 UMA/描述符越界还是 TDR 超时
