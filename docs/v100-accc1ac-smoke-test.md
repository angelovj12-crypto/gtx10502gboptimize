# V100 本地 AI 接续部署与快速测试（仅开发版）

目标：对比上一轮实测报告 [REPORT.md](../tests/reports/vodka-070-v100/REPORT.md) 的 Run A/D 新游戏确认后 33–35 秒 GPU Device Removed、Run B 暂停/UI 切换崩溃。不要重新执行完整的性能测试矩阵。

## 1. 部署

- 分支：`vodka-performance-dev`；本轮运行时代码基准：`accc1ac61850df3ec8cfcf301d1b126bf85ddedd`。本任务文档提交不改变运行时代码。
- 使用已有本地工程、上次成功的编译依赖、上游 checkout。新建独立输出与部署目录，运行 `python tools/prepare-vodka070-full.py --vodka <已有的 pinned vodka-base> --out <新目录> --ledger <新 full070.json>`。不要运行旧的 prepare-vodka-port.py。上游 scaffold = 8c65543e1b02bdb7c3c84e28a6f285f5685c7121，target = ad61e45734ef790fe2de3f16e425eb566e48fc2d。基准源码树应为 `495114793447288f66dfcfe4db9ee4e5dac166ea`。
- 按上次已经成功的 Windows MSVC/FFX/DXC 编译和部署过程编译新 runtime，确保本次 vodka.exe、全部 shader-replace（含子目录）来自同一构建。复用可信运行库；不复用旧 DXIL 或 PSO 缓存，单独使用新 cache。若已有可验证的同一源码树构建，可直接复用，避免重复编译。
- 备份上次用户提供的有效存档；只复制到此次独立测试数据目录，不覆盖旧安装或唯一存档。不得上传存档、游戏文件、exe/DLL 或缓存。构建失败先上传确切错误，不自行修源码。
- 与上次 Run C/D 完全一致：V100，驱动 582.78（如已改变如实记录），Series S，1280x720 windowed，TAAU，FG off，-Adapter V100 -CardBudget 14848，LARP_LAZY_PIPELINES=1、LARP_NO_HOLD=1、LARP_LANGUAGE=zh-CN。不要增加新兼容开关，不先打开 D3D12 Debug Layer。通过上次能正常启动的方式运行（Launch-LARP-NoMesh.ps1），确认日志中的实际 exe 路径。

## 2. 简单实测：编译完成后约 15 分钟

1. **优先 New Game**：片头循环 montage 不是 gameplay！按 Esc 打开暂停菜单 → GAME → New Game → START NEW GAME? → Enter。上次就是该路径 33/35 秒崩溃。新游戏确认后至少观察 2 分钟，若进入场景则继续直到能移动角色和转动镜头。记录确切崩溃/成功时间和 GPU removal reason。不要在片头挂机。
2. **Load Game**：如 New Game 失败，重新启动一次，用 Esc → GAME → Load Game → 选上次已成功读取的用户存档 → Enter。要看到实际操控提示并验证移动、转镜；玩 5 分钟，按 Esc 暂停再返回一次并检查能否正常运行。若 New Game 成功，也只需短测一次存档加载，无需开新档重复试。
3. **画面快速检查**（仅在可达场景）：手机用方向键 ↑（上次 bindings.ini DpadUp=Up；仅在开放手机功能的场景）；室内/室外各看一次，重点是黑屏、过曝/Bloom，不改亮度；顺便看阴影、材质、暂停地图、F10 一次。必要时开车约 1 分钟。不能到达的场景明确写 NOT TESTED，不能用片头截图替代。
4. 若崩溃，保留该次完整日志；至多额外一次同配置 DRED 复现（只有已安装 D3D12 Graphics Tools 时才用 Debug Layer），不要循环改参数或继续反复启动。短测通过不代表 40 分钟长测通过。
5. 不测试所有超分和帧生成，不调整代码，不发布，不覆盖之前报告。

## 3. 报告上传

将结果追加到 `tests/reports/vodka-070-v100/accc1ac/`，推送 `vodka-performance-dev`。包含 REPORT.md（PASS/FAIL/NOT TESTED；New Game 确认至 gameplay/崩溃的耗时、Load Game/暂停/F10/手机结果、游戏实测 FPS/显存如可获取）、full070.json、完整脱敏日志、3–5 张关键游戏窗口截图。记录实际 runtime 源码 SHA、源码树和 exe SHA256。上传前检查 git diff，只提交报告目录内的证据，不提交测试机器路径/个人信息/任何非报告文件。结束后回复提交 SHA，停止。
