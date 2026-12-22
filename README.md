# 专注单词 · 基于专注度的单词记忆闯关游戏

《软件工程》课程设计第 7 题：把「保持专注」做成通关条件，用摄像头或脑电设备实时判定专注度，达标才能翻开单词卡片；配合生命值、道具、勋章、排行榜与艾宾浩斯复习，形成「背—测—复习」闭环。

- 技术栈：Python 3.13 + Tkinter + OpenCV + SQLite（纯面向对象，无 Web 依赖）
- 平台形态：Windows 桌面程序，窗口按手机竖屏 440×880 设计，交互贴近安卓 App
- 词库：ECDICT 词库构建，共 11 380 词条，四六级/考研/雅思/托福去重覆盖 10 629 词
- 智能体：规则型「专注教练」，5 条决策规则、优先级仲裁，决策可解释、可落库、可测试
- 目录版：`dist\FocusWord\`（约 179 MB，含 `FocusWord.exe` 与 `_internal` 运行库，整个文件夹一起拷贝运行）

![首页](docs/screens/01_home.png)

---

## 1. 功能一览

| 模块 | 已实现功能 |
| --- | --- |
| 词库关卡 | 中学/高中/四级/六级/考研/雅思/托福 7 个词库；每库 50 关，默认每关 20 词（可在设置切 50 词）；按词频排序 |
| 专注度检测 | 摄像头模式（人脸朝向 + 眨眼频率）；脑电模式（α/β/θ 频段功率，支持外部数据桥接，内置模拟）；模拟模式（课堂演示） |
| 闯关机制 | 专注度 ≥70 才能翻卡/作答；低于阈值卡片变暗，点击扣心（3 秒冷却）；共 3 颗心，归零失败 |
| 答题 | 四选一；答对计分、连击加成；答错扣心并重新入队（最多 2 次） |
| 道具 | 提示（排除 2 个错误项）、跳过、复活（每关限一次）；金币购买，数量持久化 |
| 游戏化 | 三星评级、金币、连续打卡、10 个成就（进度可视化）、好友榜/全局榜（离线样例数据） |
| 过程特效 | 进入关卡「开始」图缩放放大；答对单词时人物1（左上）向人物2（右下）发射火焰，位移按 t² 加速；结算时「结束」图放大到略超出窗口。透明覆盖，不挡操作；配套开始/攻击/结束音效，受设置页「提示音」开关控制 |
| 复习 | 艾宾浩斯 1/2/4/7/15/30 天调度；答错重置为次日；启动与每 60 秒检查到期词并提醒 |
| 统计 | 累计词数、正确率、平均专注、每日时长、14 天趋势图、词库进度 |
| 智能体 | 专注解锁、休息干预、人脸丢失、疲劳检测、结算奖励；界面实时显示决策与理由，日志可回看 |
| 数据 | SQLite 持久化；CSV 导出；一键重置 |
| 专注模式 | 摄像头 / 脑电 / 模拟，可在设置中切换；摄像头不可用时自动回退模拟并提示 |

| 闯关界面 | 测试界面 |
| --- | --- |
| ![记忆](docs/screens/03_game_memorize.png) | ![测试](docs/screens/05_game_quiz.png) |

| 结算 | 统计 |
| --- | --- |
| ![结算](docs/screens/07_game_result.png) | ![统计](docs/screens/08_stats.png) |

---

## 2. 快速开始

### 2.1 方式一：直接运行目录版（免安装）

双击 `dist\FocusWord\FocusWord.exe`。整个 `FocusWord` 文件夹要一起拷贝，不能只拷 exe（`_internal` 里是运行库）；启动无需解压，进度保存在文件夹内自动生成的 `data\focusword.db`。若 Windows 提示「未知发布者」，选择「更多信息 → 仍要运行」。

重新打包：双击 `build_exe.bat`（自动安装 PyInstaller，生成 `dist\FocusWord\FocusWord.exe`，约 1 分钟）。

需要安装版时，运行 `dist\FocusWord_Setup_1.0.0.exe`：默认安装到 `%LOCALAPPDATA%\Programs\FocusWord`，安装过程中可自行选择目录（需有写入权限，进度数据库会保存在该目录的 `data` 下）；无需管理员权限，自动创建开始菜单/桌面快捷方式，并附带 README、设计报告和 UML 图。

### 2.2 方式二：源码运行（开发调试）

- Windows 10/11，Python 3.10+（开发验证版本 3.13）
- 依赖见 `requirements.txt`。**OpenCV 必须使用 4.x**：5.x 已移除 Haar 级联分类器，人脸检测会不可用。

```powershell
cd 撕咬单词疯狂
python -m pip install -r requirements.txt
python main.py            # 或双击 run.bat
```

指定不同本地用户（数据相互独立）：

```powershell
python main.py --user 张三
```

### 2.3 没有摄像头？

默认是摄像头模式。进入「我的 - 设置」切换为「模拟模式」，界面会出现专注度滑杆，方便答辩演示；切换为「脑电模式」则使用内置频段模拟器或外部桥接数据。摄像头打不开时程序会自动降级为模拟模式并提示，不会崩溃。

### 2.4 运行测试

```powershell
python -m unittest tests.test_core -v     # 19 个用例：词库/复习调度/智能体/闯关流程
python tools/smoke_ui.py                  # 自动走一遍界面并截图到 build_cache/screens
```

---

## 3. 目录结构

```
撕咬单词疯狂/
├─ main.py                  程序入口（--user 指定本地用户名）
├─ run.bat                  一键启动
├─ build_exe.bat            打包为目录版 exe
├─ build_installer.bat      生成 Windows 安装包（需 Inno Setup）
├─ installer/               Inno Setup 脚本与简体中文语言文件
├─ dist/FocusWord/          目录版程序（FocusWord.exe + _internal）
├─ requirements.txt         运行依赖
├─ data/
│  ├─ words.json            词库（11 380 词，含音标、释义、词库标签、词频）
│  └─ focusword.db          SQLite 数据库（首次运行自动创建，已在 .gitignore）
├─ assets/                  特效素材：开始/结束/人物1/人物2/攻击特效
├─ wordfocus/
│  ├─ config.py             全局常量：词库、关卡、阈值、道具、间隔
│  ├─ models.py             领域模型（Word/UserProfile/CardState/AgentContext…）
│  ├─ db.py                 SQLite 门面：用户、进度、卡片、会话、统计、日志、榜单
│  ├─ wordbank.py           词库加载、50 关切分、干扰项生成
│  ├─ scheduler.py          艾宾浩斯复习调度
│  ├─ game.py               闯关状态机（记忆→测试→结算、生命、道具、计分）
│  ├─ achievements.py       成就定义与评估
│  ├─ stats.py              统计聚合
│  ├─ focus/
│  │  ├─ base.py            FocusProvider 抽象基类
│  │  ├─ camera.py          摄像头：人脸朝向 + 眨眼频率 + 专注度平滑
│  │  ├─ eeg.py             脑电：频段功率 → 专注指数（可接外部数据）
│  │  ├─ simulated.py       模拟信号（带滑杆）
│  │  └─ agent.py           规则型智能体 FocusCoachAgent
│  └─ ui/
│     ├─ app.py             主窗口、页面路由、通知、设备生命周期
│     ├─ theme.py           颜色/字体/圆角绘制
│     ├─ widgets.py         圆角按钮、心形、进度条、折线/柱状图、滚动容器
│     ├─ base.py            页面基类与通用头部
│     ├─ effects.py         透明特效窗口：开始/结束缩放、单词攻击动画
│     └─ pages/             首页、关卡、闯关、复习、统计、成就、排行、我的、设置
├─ docs/
│  ├─ uml/                  用例图、类图、顺序图（.puml 源文件 + .png）
│  ├─ screens/              界面截图
│  └─ 软件工程设计报告.docx  课程设计报告（16 章）
├─ tools/
│  ├─ build_words.py        从 ECDICT 构建 words.json
│  ├─ render_uml.py         渲染 .puml 为 PNG
│  └─ smoke_ui.py           界面冒烟测试 + 截图
└─ tests/test_core.py       单元测试
```

---

## 4. 架构说明

分层结构，单向依赖（UI → 业务 → 数据/设备），核心逻辑不依赖 Tkinter，可单独测试。

```
┌──────────────────────────── UI 层 ────────────────────────────┐
│ FocusWordApp（路由/通知）  Home / Levels / Game / Review ...    │
│ widgets（按钮、图表、滚动容器）  theme（颜色、字体）             │
└───────────────┬───────────────────────────────┬───────────────┘
                │ 调用                           │ 每 120ms 读取
┌───────────────▼─────────────┐   ┌─────────────▼──────────────┐
│ 业务层 GameSession           │   │ 设备层 FocusProvider        │
│ 生命/道具/计分/队列/结算      │   │ Camera / EEG / Simulated    │
└──────┬──────────────┬───────┘   └─────────────┬──────────────┘
       │              │ 决策                    │ FocusReading
┌──────▼──────┐ ┌─────▼──────────┐   ┌──────────▼──────────────┐
│ 算法/规则    │ │ 数据层          │   │ 规则型智能体             │
│ Scheduler   │ │ Database(SQLite)│   │ FocusCoachAgent          │
│ Achievement │ │ WordBank(JSON)  │   │ 5 条规则 + 优先级仲裁     │
└─────────────┘ └────────────────┘   └──────────────────────────┘
```

更多细节见 `docs/uml/class.png`、`docs/uml/sequence_game.png`。

### 4.1 一次闯关的数据流

1. `GamePage` 从 `WordBank.level()` 取本关词表，创建 `GameSession`，写入 `sessions` 表。
2. `FocusProvider` 每 120 ms 产出 `FocusReading`；`GameSession.update_focus()` 调用 `FocusCoachAgent.evaluate()` 得到 `AgentDecision`，由界面控制卡片明暗/休息弹窗，并按 8 秒节流写入 `agent_log`。
3. 记忆阶段：用户点击卡片 → `reveal_memorize()` 校验专注度 → 翻面显示释义；每 5 词一组，背完立刻测这 5 词。
4. 测试阶段：`answer(index)` 判定、计分、扣心、更新 `cards` 复习状态；答错重新入队。
5. 全部完成 → `finish()` 写入 `sessions/answers/daily`，更新 `users` 金币与打卡、`progress` 星级，并评估成就。

### 4.2 专注度算法

摄像头模式（`focus/camera.py`）：

- Haar 级联检测人脸；人脸框中心相对画面中心的偏移量近似头部朝向；
- 人脸高度占比判断距离；连续帧中心位移判断晃动；
- 眼睛由可见→不可见并持续 0.08~0.7 秒记为一次眨眼，统计最近 60 秒眨眼率；
- 基础分 100，按偏移（最多 -50、-22）、距离、晃动、无眼、眨眼异常逐项扣分；
- 指数平滑：下降快（α=0.45）、恢复慢（α=0.22），避免分数抖动。

脑电模式：`focus = 100 × β /(α+β+θ) × 1.65`，指数平滑；如果 `data/eeg_stream.jsonl` 存在且 5 秒内有更新，则读取最后一行（字段 `alpha/beta/theta`，可选 `focus`），用于对接真实 BLE 设备桥接程序。

---

## 5. 智能体规则（答辩重点）

`FocusCoachAgent` 属于「规则型智能体」（课程要求：≥3 个决策分支），每次采样输出结构化决策，并保留可解释理由。

| 规则 | 触发条件 | 动作 | 优先级 |
| --- | --- | --- | --- |
| R1 专注解锁 | focus ≥ 70 / 55~69 / <55 | unlock / focus_warn / focus_block | 80 |
| R2 休息干预 | 连续低专注 ≥ 12 秒 | rest，建议 20 秒呼吸 | 100 |
| R3 人脸丢失 | 摄像头未检测到人脸 | face_missing，锁定卡片 | 90 |
| R4 疲劳检测 | 学习 ≥ 8 分钟且眨眼 ≥ 40 次/分或均专注 < 65 | fatigue，建议休息 60 秒 | 85 |
| R5 结算奖励 | 结算阶段：正确率 100% 且均专注 ≥85 / 均专注 ≥85 | bonus，得分 ×1.2 / ×1.1 | 60 |

补充规则：连续答错 ≥2 次推荐「提示」，仅剩 1 心且专注 <60 推荐「复活」，到期复习 ≥15 时在提示语中加入复习建议（这些通过 `AgentDecision.recommended_item` 表达）。

优先级仲裁：`max(candidates, key=priority)`，保证「休息/人脸丢失」优先于「解锁」。决策写入 `agent_log`（相同决策 8 秒内只记一次），设置页可查看最近 8 条，便于现场证明智能体在工作。

---

## 6. 数据库

SQLite（`data/focusword.db`），10 张表：

| 表 | 用途 | 关键字段 |
| --- | --- | --- |
| users | 用户档案与设置 | name(unique), focus_mode, focus_threshold, level_word_count, coins, streak_days |
| progress | 关卡星级 | user_id+bank+level_no 主键, stars, best_score |
| cards | 单词记忆卡 | user_id+word 主键, stage, due_date, right_count, wrong_count |
| sessions | 每次闯关/复习 | kind, seconds, answered, correct, score, avg_focus, max_combo, stars |
| answers | 逐题记录 | session_id, word, correct, focus |
| daily | 按日聚合 | user_id+day 主键, words, seconds, answered, correct, focus_sum/n |
| achievements | 成就进度 | user_id+code 主键, unlocked_at, progress |
| inventory | 道具数量 | user_id+item 主键, count |
| agent_log | 智能体决策日志 | rule, action, reason, focus, message |
| leaderboard | 离线榜单样例 | name, scope, weekly_score |

复习状态与用户数据全部本地持久化，不依赖网络；导出 CSV 位于 `data/export/`。

---

## 7. 词库构建

`data/words.json` 由 `tools/build_words.py` 从 [ECDICT](https://github.com/skywind3000/ECDICT) 生成，仅保留带 `zk/gk/cet4/cet6/ky/ielts/toefl` 标签且有中文释义的词条：

```powershell
# 下载 ecdict.csv 到 build_cache/ecdict.csv 后执行
python tools/build_words.py build_cache/ecdict.csv data/words.json
```

若要新增词库（如 GRE）：在 `build_words.py` 的 `BANK_TAGS` 与 `config.BANKS` 中各加一项，重新生成 JSON 即可；`WordBank` 会自动按词频切分 50 关。

---

## 8. 协作约定（给队友）

- **分支**：`main` 保持可运行；功能分支 `feat/xxx`，修复分支 `fix/xxx`，合并前跑完单元测试。
- **提交信息**：`feat: 增加脑电模式`、`fix: 修复卡片重复渲染`、`docs: 补充数据库说明`。
- **代码风格**：PEP 8；类名大驼峰、函数/变量小写下划线；类型标注；注释只写「为什么」，不写显而易见的「是什么」。
- **新增页面**：继承 `ui.base.BasePage`，实现 `build()`，在 `ui/app.py` 的 `pages` 字典注册，需要底部导航时加入 `NAV_ITEMS`。
- **修改阈值/间隔**：统一改 `config.py`，不要在各页面写魔法数字。
- **新增设备**：继承 `focus.base.FocusProvider`，实现 `start/stop/read`，在 `FocusWordApp.create_focus_provider()` 注册即可，业务层不需要改动。
- **测试**：涉及 `GameSession`/`FocusCoachAgent`/`ReviewScheduler` 的改动必须补 `tests/test_core.py` 用例。

---

## 9. 常见问题

| 问题 | 处理 |
| --- | --- |
| 双击 exe 没反应或提示缺少文件 | 目录版必须整个 FocusWord 文件夹一起拷贝，单独拷 exe 无法运行（依赖在 `_internal` 中） |
| exe 被安全软件拦截 | PyInstaller 打包的程序常被误报，添加信任或改用源码运行 |
| 启动报 `No module named cv2` | `pip install -r requirements.txt` |
| 报 `module 'cv2' has no attribute 'CascadeClassifier'` | 环境里装了 OpenCV 5.x：`pip uninstall opencv-python` 后再装 `opencv-python-headless==4.10.0.84` |
| 摄像头模式一直提示「未检测到人脸」 | 确认摄像头未被占用、光线充足、正对屏幕；或改用模拟/脑电模式 |
| 安装依赖后摄像头仍不可用 | 检查 OpenCV 是否为 4.x：`python -c "import cv2; print(cv2.__version__)"`；5.x 需降级 |
| 窗口比屏幕高 | 程序默认 440×880；高 DPI 屏幕可在系统显示设置中调整缩放，或直接拖动窗口 |
| 想清空演示数据 | 我的 - 设置 - 重置本机学习数据 |
| 复习列表为空 | 新学的词次日才进入复习队列，属正常现象 |
| 排行榜数据是假的？ | 是离线演示样例（20 全局 + 8 好友），接口已按真实榜单结构设计，接服务器只需替换 `Database.leaderboard()` 数据源 |

---

## 10. 交付物

| 交付物 | 位置 |
| --- | --- |
| 可执行程序（目录版） | `dist\FocusWord\FocusWord.exe`（整个 FocusWord 文件夹一起拷贝） |
| Windows 安装包 | `dist/FocusWord_Setup_1.0.0.exe` |
| 可运行源码 | `main.py` / `run.bat`，打包脚本 `build_exe.bat` |
| 词库 | `data/words.json` |
| UML 源文件与图片 | `docs/uml/` |
| 课程设计报告（16 章） | `docs/软件工程设计报告.docx` |
| 3 分钟演示视频（字幕 + 配乐） | `docs/演示视频.mp4`（可用 `tools/record_demo.py` 重新录制） |
| 界面截图 | `docs/screens/` |
| 单元测试 | `tests/test_core.py` |
| 构建与渲染脚本 | `tools/` |

词库来源：ECDICT（MIT License）。本项目仅用于课程学习。
