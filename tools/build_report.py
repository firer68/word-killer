"""按学校《软件工程课设大作业模板》生成课程设计报告。

用法:
    python tools/build_report.py
输入:
    tools/report_template.docx      模板（答题纸 + 实验报告封面 + 批阅表）
    docs/screens/*.png              界面截图
    docs/uml/*.png                  UML 图
输出:
    docs/软件工程设计报告.docx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("report_template.docx")
OUT = ROOT / "docs" / "软件工程设计报告.docx"
SCREENS = ROOT / "docs" / "screens"
UML = ROOT / "docs" / "uml"

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
MONO_FONT = "Consolas"


# ---------------------------------------------------------------------- 基础排版
def set_font(run, name: str = BODY_FONT, size: float = 12, bold: bool = False,
             color: RGBColor | None = None) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)


def outline(p, level: int) -> None:
    ppr = p._p.get_or_add_pPr()
    lvl = OxmlElement("w:outlineLvl")
    lvl.set(qn("w:val"), str(level - 1))
    ppr.append(lvl)


def heading(doc, text: str, level: int = 1) -> None:
    if level == 1:
        p = doc.add_paragraph(style="Heading 1")
    else:
        p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(14 if level == 1 else 10)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.4
    run = p.add_run(text)
    size = {1: 15, 2: 13, 3: 12}[level]
    set_font(run, HEAD_FONT, size, bold=True, color=RGBColor(0, 0, 0))
    outline(p, level)


def para(doc, text: str, indent: bool = True, size: float = 12,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, after: float = 0) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(after)
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    p.alignment = align
    run = p.add_run(text)
    set_font(run, BODY_FONT, size)


def bullet(doc, text: str, size: float = 12) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.left_indent = Pt(size * 2)
    pf.first_line_indent = Pt(-size)
    p.add_run("· ")
    run = p.add_run(text)
    set_font(run, BODY_FONT, size)
    set_font(p.runs[0], BODY_FONT, size)


def caption(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    set_font(run, BODY_FONT, 10.5, bold=True)


def shade(cell, fill: str = "F2F3F4") -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def table(doc, headers, rows, widths=None, size: float = 10.5,
          first_col_center: bool = True) -> None:
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, head in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        shade(cell)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        set_font(p.add_run(head), HEAD_FONT, size, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cell = cells[i]
            cell.text = ""
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.alignment = (WD_ALIGN_PARAGRAPH.CENTER
                           if (i == 0 and first_col_center) else WD_ALIGN_PARAGRAPH.LEFT)
            set_font(p.add_run(str(value)), BODY_FONT, size)
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def code(doc, text: str) -> None:
    lines = text.strip("\n").split("\n")
    for line in lines:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.0
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.left_indent = Pt(16)
        pf.first_line_indent = Pt(0)
        ppr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F4F5F6")
        ppr.append(shd)
        set_font(p.add_run(line if line.strip() else " "), MONO_FONT, 9)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def figure_row(doc, items, width: float = 6.2) -> None:
    """一行并排若干张图，items = [(图片路径, 图题), ...]。"""
    t = doc.add_table(rows=1, cols=len(items))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (path, text) in enumerate(items):
        cell = t.rows[0].cells[i]
        cell.width = Cm(width + 0.5)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(path), width=Cm(width))
        cap = cell.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(4)
        set_font(cap.add_run(text), BODY_FONT, 10.5, bold=True)


def figure(doc, path: Path, text: str, width: float = 13.5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width))
    caption(doc, text)


# ---------------------------------------------------------------------- 封面填写
def fill_cover(doc: Document) -> None:
    covers = {
        "班    级：": "班    级：            物联网一班（2025 级）",
        "报 告 人：": "报 告 人：            史泽生（组长）、陈子豪",
        "学    号：": "学    号：            202500601007、202500601060",
        "实验地点：": "实验地点：            深圳技术大学 教学楼",
        "实验时间：": "实验时间：            2026 年 12 月 15 日 ～ 12 月 25 日",
        "提交时间：": "提交时间：            2026 年 12 月 25 日",
    }
    for p in doc.paragraphs:
        text = p.text.strip()
        for key, value in covers.items():
            if text.startswith(key) and p.runs:
                p.runs[0].text = value
                for run in p.runs[1:]:
                    run._element.getparent().remove(run._element)

    sheet = doc.tables[0]
    members = [
        ("202500601007", "史泽生（组长）"),
        ("202500601060", "陈子豪"),
    ]
    for row_index, (sid, name) in enumerate(members, start=1):
        row = sheet.rows[row_index]
        row.cells[2].text = sid
        row.cells[5].text = name
        row.cells[11].text = "物联网一班"
        for cell in (row.cells[2], row.cells[5], row.cells[11]):
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in cell.paragraphs[0].runs:
                set_font(run, BODY_FONT, 12)
    topic = sheet.rows[7].cells[1]
    topic.text = "基于专注度的单词记忆闯关游戏（软件工程课程设计 第 7 题）"
    for run in topic.paragraphs[0].runs:
        set_font(run, BODY_FONT, 12)


# ---------------------------------------------------------------------- 正文
def build_intro(doc: Document) -> None:
    heading(doc, "一、任务描述", 1)

    heading(doc, "1.1 选题背景", 2)
    para(doc, "背单词是英语学习中最依赖持续注意力的环节。现实中「打开软件背十分钟，真正看进去不到三分钟」"
              "非常普遍，而现有单词软件基本只统计「背了多少个」，无法判断学习者当时是否真的在看屏幕，"
              "更无法阻止「手指在点、眼睛在看手机」的无效学习。")
    para(doc, "本课题把「专注度」引入闯关机制：由摄像头实时估计学习者的人脸朝向与眨眼状态，只有被判定为专注时"
              "才能翻开单词卡、提交答案；专注度不达标时卡片会变暗，点击还会损失生命值。这样一来，"
              "注意力本身成了通关资源，「专注」从一句口号变成可度量、可反馈的游戏规则。项目同时覆盖"
              "需求分析、架构设计、编码实现、单元测试、打包部署与文档交付的完整软件工程流程。")

    heading(doc, "1.2 课题任务与目标", 2)
    para(doc, "课程设计第 7 题为「基于专注度的单词记忆闯关游戏」，任务要求可以归纳为五个方面：")
    bullet(doc, "建立分级词库，按关卡组织学习内容，并按词频由易到难排列；")
    bullet(doc, "通过摄像头（或脑电、模拟信号）实时估计专注度，并将其作为翻卡与作答的前置条件；")
    bullet(doc, "具备完整的游戏循环：生命值、计分、连击、道具、结算、成就与排行榜；")
    bullet(doc, "按艾宾浩斯遗忘曲线安排复习，形成「背—测—复习」闭环；")
    bullet(doc, "以 Windows 桌面程序形式交付，提供可执行文件和安装包，并配套课程设计报告与演示视频。")
    para(doc, "最终目标是在不依赖网络与云服务的前提下，交付一个可演示、可安装、可测试的单机桌面游戏："
              "双击即用、断网可用、进度本地保存，同时具备课程设计所要求的智能体与软件工程文档。")

    heading(doc, "1.3 需求分析", 2)
    heading(doc, "1.3.1 功能需求", 3)
    para(doc, "根据题目要求与课堂演示场景，梳理出 10 项功能需求，见表 1-1。")
    table(doc, ["编号", "需求名称", "需求描述", "优先级"], [
        ["FR-01", "词库与关卡", "7 个词库（中学/高中/四级/六级/考研/雅思/托福），每库 50 关，按词频排序，每关 20 或 50 词", "高"],
        ["FR-02", "专注度采集", "摄像头、脑电、模拟三种模式，实时输出 0~100 的专注度与状态文本", "高"],
        ["FR-03", "专注解锁", "专注度 ≥ 70 才允许翻卡与作答；低于阈值点击卡片扣生命值（3 秒冷却）", "高"],
        ["FR-04", "闯关答题", "四选一；答对计分并叠加连击，答错扣心并重新入队（同一词最多补考 2 次）", "高"],
        ["FR-05", "道具系统", "提示（排除两项）、跳过、复活；金币购买，数量本地持久化", "中"],
        ["FR-06", "复习调度", "艾宾浩斯 1/2/4/7/15/30 天间隔，到期自动提醒，答错重置为次日", "高"],
        ["FR-07", "智能体", "专注教练实时决策（解锁/休息/人脸丢失/疲劳/结算奖励）＋ 离线聊天陪练", "中"],
        ["FR-08", "数据与统计", "SQLite 持久化；累计词数、正确率、平均专注、14 天趋势、CSV 导出", "中"],
        ["FR-09", "过程特效", "开始/攻击/结束特效与配套音效，受设置页「提示音」开关统一控制", "中"],
        ["FR-10", "交付形态", "目录版 exe 与可自选安装目录的安装包，含 README、报告与 UML 图", "高"],
    ], widths=[1.6, 3.0, 8.6, 1.8])

    heading(doc, "1.3.2 非功能需求", 3)
    table(doc, ["编号", "质量属性", "具体要求"], [
        ["NFR-01", "性能", "摄像头 640×480、采样约 20 帧/秒；界面操作响应 < 100 ms；冷启动 < 3 s"],
        ["NFR-02", "易用性", "440×880 手机竖屏布局，单窗口页面路由，关键操作不超过两级"],
        ["NFR-03", "兼容性", "Windows 10/11；Python 3.10+；OpenCV 必须为 4.x（5.x 已移除 Haar 级联）"],
        ["NFR-04", "可靠性", "摄像头被占用或读取失败时自动降级为模拟模式，不得阻塞进入关卡"],
        ["NFR-05", "可维护性", "分层架构、类型注解、19 个单元测试、Git 分支提交与合并前回归"],
        ["NFR-06", "可移植性", "支持中文安装路径；安装包无需管理员权限，可安装到用户目录"],
    ], widths=[1.8, 2.8, 10.4], first_col_center=True)

    heading(doc, "1.3.3 用例分析", 3)
    para(doc, "系统主要参与者为「学习者」，系统内部还有「专注教练智能体」与「离线陪练智能体」两个主动对象："
              "前者根据专注度实时放行或拦截操作，后者在学习者主动提问时承担出题、讲解与建议。"
              "学习者可以完成浏览关卡、记忆单词、答题闯关、使用道具、复习、查看统计与成就、与陪练对话等用例，"
              "所有用例都依赖「采集专注度」这一被包含用例，见图 1-1。")
    figure(doc, UML / "usecase.png", "图 1-1 系统用例图", width=13.0)

    heading(doc, "1.4 开发环境与技术选型", 2)
    para(doc, "技术选型围绕「单机、免安装依赖、可打包成 exe」展开，具体见表 1-3。")
    table(doc, ["类别", "选型", "选择理由"], [
        ["操作系统", "Windows 11", "目标运行环境为 Windows 10/11 桌面"],
        ["开发语言", "Python 3.13", "生态完善、开发效率高，适合课程设计规模"],
        ["界面框架", "Tkinter（标准库）", "零额外依赖、可完全自绘、打包体积可控"],
        ["计算机视觉", "OpenCV 4.10.0 + NumPy", "Haar 级联做人脸/眼睛检测；5.x 移除 Haar，故锁定 4.10"],
        ["数据存储", "SQLite 3", "单文件、免安装、支持事务，适合本地学习数据"],
        ["智能体", "自研规则引擎", "决策可解释、可落库、可单元测试，无需联网与大模型"],
        ["打包部署", "PyInstaller 6 + Inno Setup 6", "目录版 exe 与可自选目录的安装包"],
        ["测试与版本", "unittest + Git/GitHub", "19 个用例；分支提交、合并前回归"],
    ], widths=[2.4, 5.0, 7.6])

    heading(doc, "1.5 小组分工与任务量", 2)
    para(doc, "小组共 2 人，按模块边界划分任务：组长负责核心玩法与设备侧，组员负责陪练智能体与音频侧，"
              "公共接口（领域模型与全局常量）在编码前先行约定，双方通过 GitHub 提交，合并前必须通过单元测试。"
              "任务量按投入工时与交付模块折算，见表 1-4。")
    table(doc, ["姓名", "学号", "角色", "主要工作", "任务量"], [
        ["史泽生", "202500601007", "组长（队长）",
         "需求分析与总体架构、数据库设计；词库构建与分关；摄像头/脑电/模拟专注度检测；"
         "闯关状态机、生命值与道具；复习调度、统计、成就与排行榜；Tkinter 界面与过程特效；"
         "单元测试、打包与安装包；报告与演示视频", "65%"],
        ["陈子豪", "202500601060", "组员",
         "离线陪练聊天智能体（意图识别、出题、讲解、学习建议）；音效与背景音乐素材处理及播放封装"
         "（开始/攻击/结束音效、设置开关联动）；界面素材适配与联调测试", "35%"],
        ["合计", "—", "—", "—", "100%"],
    ], widths=[1.8, 2.6, 2.2, 6.9, 1.5])


def build_impl(doc: Document) -> None:
    heading(doc, "二、代码实现", 1)

    heading(doc, "2.1 总体架构", 2)
    para(doc, "程序采用分层架构，自上而下分为表现层、业务层、领域层、数据层与设备抽象层，"
              "上层只依赖下层接口，设备差异被 FocusProvider 抽象屏蔽，具体分层见表 2-1。")
    table(doc, ["层次", "主要模块", "职责"], [
        ["表现层", "ui/app、ui/pages、theme、effects、audio", "页面路由、界面绘制与交互、过程特效与音效播放"],
        ["业务层", "game、scheduler、stats、achievements、focus/agent", "闯关流程、复习调度、统计聚合、成就评估、智能体决策"],
        ["领域层", "models、config", "领域模型与全局常量，不依赖界面与数据库"],
        ["数据层", "db、wordbank、data/words.json", "SQLite 门面、词库加载、分关与干扰项生成"],
        ["设备抽象层", "focus/base、camera、eeg、simulated", "统一专注度数据源接口，屏蔽摄像头/脑电/模拟差异"],
        ["支撑层", "tools、tests", "词库与报告生成、演示视频录制、单元测试与界面冒烟测试"],
    ], widths=[2.2, 5.4, 7.4])
    para(doc, "一次典型交互的数据流为：摄像头线程每 50 ms 产出一帧检测结果，写入 CameraFocusDetector 的读数；"
              "GameSession.update_focus() 用该读数更新连续低专注时长并交给 FocusCoachAgent 决策；"
              "决策结果返回界面，驱动卡片解锁/变暗与提示文案，同时以节流方式写入 agent_log 表，供「智能体」面板回看。")

    heading(doc, "2.2 词库与关卡组织", 2)
    para(doc, "词库基于开源 ECDICT 词典，经 tools/build_words.py 清洗后生成 data/words.json，共 11 380 条词条，"
              "覆盖四六级、考研、雅思、托福去重后 10 629 词；每条记录包含单词、音标、中文释义、所属词库与词频序号。"
              "7 个词库各切分为 50 关，默认每关 20 词，可在设置中切换为 50 词。")
    para(doc, "分关采用「按词频升序切片」的简单策略：先取出该词库全部词条并按词频排序，再按关卡容量切片，"
              "因此第 1 关永远是最常用的词；干扰项从同一词库随机抽取 3 个释义不同的词，保证四个选项互不重复。"
              "关卡解锁规则为：第 1 关默认可玩，第 n 关需要第 n−1 关拿到至少一星。")
    code(doc, '''def is_level_unlocked(self, bank: str, level_no: int) -> bool:
    if level_no <= 1:
        return True
    best = self.db.best_progress(self.user.id).get(bank, 0)
    return level_no <= best + 1          # 最高通关 +1 即下一关''')
    para(doc, "为避免「背完就忘」，答对后的单词立即写入 cards 表并进入复习队列，关卡的星级、最佳分数、"
              "正确率写入 progress 表，成为关卡地图上的展示依据。")

    heading(doc, "2.3 数据持久化", 2)
    para(doc, "数据层使用 SQLite，单文件落在程序目录的 data/focusword.db，免安装、可随目录版整体拷贝。"
              "db.py 以「数据库门面」的形式对外暴露 save_card、finish_session、bump_daily、log_decision 等方法，"
              "业务层不直接拼 SQL。共 9 张表，见表 2-2。")
    table(doc, ["表名", "作用"], [
        ["users", "用户、当前词库、专注模式与阈值、金币、累计时长、连续打卡"],
        ["progress", "每用户每词库每关的最佳星级/分数/正确率"],
        ["cards", "单词卡片：复习阶段、到期日、对错次数"],
        ["sessions", "闯关与复习会话：时长、题量、正确数、得分、平均专注、最大连击"],
        ["answers", "逐题作答明细：单词、对错、作答时专注度、时间戳"],
        ["daily", "每日词数、时长、作答/正确数、专注度累计"],
        ["achievements", "成就解锁状态与进度"],
        ["inventory", "道具数量（提示/跳过/复活）"],
        ["agent_log", "智能体决策日志：规则、动作、理由、当时专注度"],
    ], widths=[3.0, 11.6])
    para(doc, "所有写操作通过参数化 SQL 执行，避免拼接字符串；同一用户的进度、卡片、道具都以 user_id 作为联合主键，"
              "支持 main.py --user 指定不同本地用户，数据互不影响。统计页所需的 14 天趋势直接由 daily 表聚合，"
              "导出功能把会话与作答明细写成 CSV，便于课后分析。")

    heading(doc, "2.4 专注度检测", 2)
    heading(doc, "2.4.1 统一接口与三种实现", 3)
    para(doc, "设备层定义抽象基类 FocusProvider，暴露 start/stop/read 三个方法与 mode、title 两个属性，"
              "上层只面向接口编程。三种实现见表 2-3，切换入口在「我的—设置」。")
    table(doc, ["模式", "实现类", "原理与适用场景"], [
        ["摄像头", "CameraFocusDetector", "Haar 人脸＋眼睛检测，人脸偏移、距离、抖动、眨眼综合评分；正常演示"],
        ["脑电", "EEGFocusDetector", "α/β/θ 频段功率按公式换算为专注指数；支持外部数据桥接，内置频段模拟"],
        ["模拟", "SimulatedFocusDetector", "提供专注度滑杆；无摄像头时的课堂演示与自动化测试"],
    ], widths=[2.0, 4.6, 8.0])

    heading(doc, "2.4.2 摄像头专注度算法", 3)
    para(doc, "摄像头线程把画面缩放到 320×240 后做灰度检测，以降低单帧开销；检测到多张人脸时取面积最大者，"
              "再换算回 640×480 坐标。专注度按「满分 100 减惩罚项」计算：横向偏移、纵向偏移、距离过远/过近、"
              "头部晃动、眼睛不可见各扣一定分值；同时用眼睛「可见→不可见→可见」的时间窗（0.08~0.7 s）判定一次眨眼，"
              "滚动统计近 60 秒眨眼频率，频率过高判为疲劳、长时间不眨眼判为走神。")
    para(doc, "为避免分数剧烈跳动，最终分数做指数平滑：下降快（α=0.45）、恢复慢（α=0.22），"
              "使「分心」能被迅速捕捉，而「重新专注」不会被瞬间拉满。核心代码如下：")
    code(doc, '''penalty = 0.0
penalty += min(50.0, abs(offset_x) * 120)        # 横向偏移
penalty += min(22.0, abs(offset_y) * 70)         # 纵向偏移
if face_ratio < 0.22:
    penalty += (0.22 - face_ratio) * 120         # 距离过远
elif face_ratio > 0.72:
    penalty += (face_ratio - 0.72) * 80          # 距离过近
eyes = self._eye.detectMultiScale(roi, 1.12, 5, minSize=(18, 18))
if len(eyes) < 1:
    penalty += 10.0                              # 眼睛不可见
target = 100.0 - penalty
blink_rate, blinked = self._track_blink(len(eyes) >= 1, now)
alpha = 0.45 if target < self._score else 0.22   # 下降快、恢复慢
self._score += (target - self._score) * alpha''')

    heading(doc, "2.4.3 中文路径下模型加载失败的定位与修复", 3)
    para(doc, "测试阶段出现「人脸检测模型加载失败」：程序能启动，但一进入关卡就回退到模拟模式。"
              "逐步排查后确认与摄像头无关——把 OpenCV 自带的 haarcascade_frontalface_default.xml 分别放到 "
              "C:\\ProgramData\\ 与 H:\\撕咬单词疯狂\\ 两个目录，用同一份代码加载，前者 empty() 为 False，"
              "后者为 True，OpenCV 日志给出 Can't open file ... in read mode。")
    para(doc, "根因是 cv2.CascadeClassifier 的文件打开接口使用窄字符（ANSI）路径，遇到中文目录会直接失败，"
              "与 OpenCV 版本和模型文件本身无关。修复思路是「把模型搬到纯英文目录再加载」：优先复制到 "
              "%LOCALAPPDATA%\\FocusWord\\models，其次 %PROGRAMDATA% 与临时目录，复制结果做进程内缓存；"
              "同时在 assets 中内置两份级联模型并随 PyInstaller 打包，作为模型缺失时的兜底。关键代码如下：")
    code(doc, '''def _ensure_ascii(path: Path) -> str:
    """OpenCV 的 CascadeClassifier 打不开中文路径，先复制到纯英文目录。"""
    if str(path).isascii():
        return str(path)
    for base in (os.environ.get("LOCALAPPDATA"), os.environ.get("PROGRAMDATA"),
                 tempfile.gettempdir()):
        if not base or not str(base).isascii():
            continue
        target = Path(base) / "FocusWord" / "models" / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.stat().st_size != path.stat().st_size:
            shutil.copyfile(path, target)
        _MODEL_CACHE[path.name] = str(target)
        return str(target)
    return str(path)''')
    para(doc, "修复后在中文目录下重新打包目录版与安装包，模型加载成功，摄像头模式可以正常输出专注度；"
              "该缺陷也写入了测试回归清单，作为交付前的必查项。")

    heading(doc, "2.5 闯关状态机", 2)
    para(doc, "闯关流程由 GameSession 状态机驱动，阶段依次为 memorize（记忆）→ quiz（测试）→ result（结算），"
              "生命值归零进入 failed。记忆阶段逐张展示单词卡，专注度达标才能翻开释义；"
              "测试阶段四选一作答，答对按「基础分 100 + 连击加成 + 专注加成」计分，"
              "答错扣一颗心并把该词重新入队，同一词最多补考 2 次；共 3 颗心，归零即失败。")
    code(doc, '''focus_bonus = max(0, self.last_reading.score - self.threshold) * 2
points = int((100 + min(self.combo, 10) * 10 + focus_bonus)
             * self.decision.score_multiplier)
self.score += points
card = self.scheduler.on_correct(card, q.word.word, self.bank)''')
    para(doc, "道具与结算规则：提示消耗后排除两个错误选项，跳过直接换题，复活恢复一颗心且每关限一次；"
              "结算按正确率给星（≥90% 三星、≥75% 两星、≥50% 一星），金币 = 得分/10 + 星级×5 + "
              "高专注奖励，并由智能体按平均专注再乘 1.0~1.2 的加成系数。")
    para(doc, "界面在专注度不达标时把卡片置灰，并在 3 秒冷却内拦截点击；若用户仍点击，则触发扣心逻辑，"
              "以此保证「专注」是硬约束而非装饰。")

    heading(doc, "2.6 复习调度", 2)
    para(doc, "复习模块按艾宾浩斯遗忘曲线实现：卡片初始 stage=0，答对后 stage 前进一格，"
              "到期日按 1、2、4、7、15、30 天依次顺延；答错则重置为 stage=0、次日到期。"
              "程序启动 2.5 秒后检查一次到期数量，此后每 60 秒轮询一次，若存在到期词则弹出底部提示与右下角桌面浮窗，"
              "同一提醒 30 分钟内不重复。复习页按到期日排序出题，答完即时更新卡片状态。")

    heading(doc, "2.7 规则型专注教练智能体", 2)
    para(doc, "专注教练智能体采用规则引擎实现，感知输入包括当前专注度、连续低专注时长、人脸是否可见、"
              "学习时长、眨眼频率、连击、连错次数、剩余生命与到期复习数，决策输出包含动作、提示语、是否放行、"
              "优先级与理由。规则之间存在冲突时按优先级仲裁，取优先级最高者，具体规则见表 2-4。")
    table(doc, ["优先级", "规则", "触发条件", "决策"], [
        ["100", "R2-休息干预", "连续 12 s 专注度 < 55", "不放行，建议做 20 s 深呼吸"],
        ["90", "R3-人脸丢失", "摄像头模式未检测到人脸", "不放行，提示正对屏幕"],
        ["85", "R4-疲劳检测", "已学 ≥ 8 min 且（眨眼 ≥ 40 次/分 或 平均专注 < 65）", "建议休息 60 s"],
        ["80", "R1-专注解锁", "专注 ≥ 70 / 55~69 / < 55", "解锁 / 警告 / 锁定卡片"],
        ["60", "R5-结算奖励", "结算时平均专注 ≥ 85", "分数 ×1.1~1.2 或金币加成"],
    ], widths=[1.6, 3.2, 6.2, 4.6])
    para(doc, "除仲裁外，智能体还会做「建议增强」：连续答错 2 次时推荐使用提示，仅剩一颗心且专注偏低时提示准备复活，"
              "到期复习词超过 15 个时在消息末尾追加复习建议。每条决策都带 reason 字段，并写入 agent_log 表，"
              "界面「智能体」面板可回看最近决策，做到「可解释」。")
    code(doc, '''candidates = [self._rule_focus_gate(ctx)]
if ctx.low_focus_seconds >= AGENT_LOW_SECONDS:
    candidates.append(self._rule_rest(ctx))
if not ctx.face_found:
    candidates.append(self._rule_face_missing(ctx))
if ctx.elapsed_seconds >= 480 and (ctx.blink_rate >= 40 or ctx.avg_focus < 65):
    candidates.append(self._rule_fatigue(ctx))
decision = max(candidates, key=lambda d: d.priority)''')
    para(doc, "同等决策通过 should_emit() 做 8 秒节流，避免同一提示反复写入日志与闪烁界面。")

    heading(doc, "2.8 界面、过程特效与音效", 2)
    para(doc, "界面以 440×880 的手机竖屏为基准，主窗口只保留一个容器，通过 show(name) 做页面路由，"
              "底部导航固定 6 个入口（首页、关卡、陪练、复习、统计、我的），配色与字号集中在 theme.py，"
              "保证全局一致。")
    para(doc, "过程特效用独立的透明覆盖层实现：进入关卡时「开始」图从 0.6 倍放大到 1.15 倍并略微超出窗口；"
              "每答对一题，人物 1（左上）向人物 2（右下）发射火焰，位移按 t² 加速，命中后人物 2 抖动并飘出伤害数字；"
              "结算时「结束」图从 1.0 放大到 1.3 倍。覆盖层不接收鼠标事件，因此不遮挡操作按钮。"
              "攻击轨迹的核心计算如下：")
    code(doc, '''t = min(1.0, elapsed / self.duration)
ease = t * t                                  # 逐渐加速
x = start_x + (end_x - start_x) * ease
y = start_y + (end_y - start_y) * ease
self.canvas.coords(self._flame, x, y)''')
    para(doc, "音效与背景音乐由 ui/audio.py 统一封装：启动时播放 BGM，进入关卡、答对攻击、结算分别播放对应音效，"
              "全部受设置页「提示音」开关控制；音频素材在进入仓库前做了响度归一化，避免突然爆音。")

    heading(doc, "2.9 离线陪练聊天智能体", 2)
    para(doc, "陪练智能体是完全离线的规则型对话系统：先对输入做关键词与句式匹配，识别「打招呼、要题、问释义、"
              "求建议、闲聊」等意图，再调用词库与复习数据生成回复。例如识别到「考考我」时从当前词库抽词出四选一小题，"
              "答错给出释义与例句式记忆提示；识别到「我好困」时结合当前专注度给出休息或换词库的建议。"
              "对话状态（当前题目、上次建议）保存在页面对象中，不依赖网络与大模型，答辩现场断网也能演示。")

    heading(doc, "2.10 测试与打包", 2)
    para(doc, "单元测试覆盖词库、复习调度、智能体与闯关流程四类核心逻辑，共 19 个用例，见表 2-5；"
              "界面层另有 tools/smoke_ui.py 自动遍历 13 个页面并截图，作为打包前的冒烟检查。")
    table(doc, ["用例类别", "数量", "覆盖内容"], [
        ["词库与分关", "5", "词库加载、关卡可用数、干扰项唯一性、按词频排序"],
        ["复习调度", "4", "间隔推进、答错重置、到期统计、阶段上限"],
        ["智能体", "5", "专注解锁、警告区、休息干预、人脸丢失、结算加成"],
        ["闯关流程", "5", "生命值、道具、计分与连击、三星判定、失败流程"],
        ["合计", "19", "python -m unittest tests.test_core 全部通过"],
    ], widths=[3.0, 1.6, 10.0])
    para(doc, "打包分两步：先用 PyInstaller 以 --onedir 方式生成 dist\\FocusWord（含 _internal 运行库，约 179 MB），"
              "再用 Inno Setup 生成 dist\\FocusWord_Setup_1.0.0.exe（约 51.6 MB）。安装包默认安装到用户目录，"
              "安装过程可自选路径、无需管理员权限，并排除 data\\*.db，避免升级时覆盖学习者进度。")
    para(doc, "需要说明的是，OpenCV 必须锁定 4.10.0：OpenCV 5.x 已移除 Haar 级联分类器，升级后摄像头模式会直接不可用，"
              "因此 requirements.txt 中以 ==4.10.0.84 固定版本。")


def build_result(doc: Document) -> None:
    heading(doc, "三、运行结果", 1)
    para(doc, "以下截图均来自实际运行的程序（440×880 窗口），顺序与演示流程一致。")

    heading(doc, "3.1 首页与关卡地图", 2)
    figure_row(doc, [(SCREENS / "01_home.png", "图 3-1 首页"),
                     (SCREENS / "02_levels.png", "图 3-2 关卡地图")])
    para(doc, "首页展示今日学习时长、连续打卡与到期复习数；关卡地图按词库分 50 关，已通关显示星级，"
              "未解锁的关卡置灰并提示「先通过上一关」。")

    heading(doc, "3.2 进入关卡特效", 2)
    figure_row(doc, [(SCREENS / "03_intro.png", "图 3-3 「开始」图缩放特效")])
    para(doc, "点击关卡后，「开始」图从 0.6 倍放大到 1.15 倍并短暂超出窗口边界，配合开始音效，形成入场仪式感。")

    heading(doc, "3.3 记忆与测试", 2)
    figure_row(doc, [(SCREENS / "03_game_memorize.png", "图 3-4 记忆阶段"),
                     (SCREENS / "05_game_quiz.png", "图 3-5 测试阶段")])
    para(doc, "记忆阶段逐词展示，专注度达标才能翻卡；测试阶段右上角实时显示专注度，低于 70 时卡片变暗并锁定点击，"
              "顶部同时显示生命值与当前得分。")

    heading(doc, "3.4 答题反馈与攻击特效", 2)
    figure_row(doc, [(SCREENS / "06b_battle.png", "图 3-6 答对后的攻击特效"),
                     (SCREENS / "06_game_feedback.png", "图 3-7 答题反馈")])
    para(doc, "答对后人物 1 向人物 2 发射火焰，位移按 t² 加速，命中后出现抖动与伤害数字；"
              "反馈区同时给出正确选项与释义，连击数随连续答对累加。")

    heading(doc, "3.5 结算与结束特效", 2)
    figure_row(doc, [(SCREENS / "07_game_result.png", "图 3-8 结算页"),
                     (SCREENS / "07b_outro.png", "图 3-9 「结束」图缩放特效")])
    para(doc, "结算页展示星级、得分、正确率、平均专注、最大连击与金币奖励，并给出智能体的结算评语；"
              "「结束」图放大到 1.3 倍，略超出窗口，作为一次闯关的收尾。")

    heading(doc, "3.6 统计、复习与激励", 2)
    figure_row(doc, [(SCREENS / "08_stats.png", "图 3-10 学习统计"),
                     (SCREENS / "12_review.png", "图 3-11 到期复习")])
    figure_row(doc, [(SCREENS / "09_achievements.png", "图 3-12 成就墙"),
                     (SCREENS / "13_ranking.png", "图 3-13 排行榜")])
    para(doc, "统计页聚合累计词数、正确率、平均专注与 14 天趋势；复习页按到期日列出待复习单词；"
              "成就墙展示 10 个成就及进度，排行榜提供好友榜与全局榜（离线样例数据），用于课堂演示。")

    heading(doc, "3.7 陪练智能体与设置", 2)
    figure_row(doc, [(SCREENS / "20_chat_init.png", "图 3-14 陪练起始界面"),
                     (SCREENS / "22_chat_advice.png", "图 3-15 陪练给出建议")])
    figure(doc, SCREENS / "11_settings.png", "图 3-16 设置页（专注模式、阈值、每关词数、提示音）", width=7.2)
    para(doc, "陪练界面支持「考考我」「讲讲这个词」「我有点困」等自然输入，回复中引用当前词库与专注度；"
              "设置页可切换摄像头/脑电/模拟三种模式、调整专注阈值与每关词数、开关提示音。")

    heading(doc, "3.8 测试、打包与安装结果", 2)
    table(doc, ["检查项", "结果"], [
        ["单元测试", "19/19 通过，耗时 0.9 s"],
        ["界面冒烟测试", "tools/smoke_ui.py 遍历 13 个页面并生成截图，无异常"],
        ["目录版启动", "中文路径（H:\\撕咬单词疯狂\\...\\dist\\FocusWord）下持续运行，无异常退出"],
        ["安装包", "51.6 MB；静默安装到指定目录、启动、静默卸载均正常"],
        ["人脸模型回归", "中文路径下模型加载成功，摄像头模式可输出专注度"],
    ], widths=[3.6, 11.0])
    para(doc, "交付物清单见表 3-2，压缩包按「第7组 基于专注度的单词记忆闯关游戏」命名，内含报告（docx 与 PDF）、"
              "团队汇报 PPT、源代码与安装包。")
    table(doc, ["文件/目录", "说明"], [
        ["提交材料/01_报告", "本报告的 docx 与 PDF 版本"],
        ["提交材料/02_团队汇报PPT", "答辩用 PPT，封面标注组长与成员"],
        ["提交材料/03_源代码", "完整源码（含 README、测试与 tools 脚本），不含构建产物"],
        ["提交材料/04_可执行程序", "FocusWord_Setup_1.0.0.exe 安装包与使用说明"],
        ["docs/uml", "用例图、类图、顺序图（.puml 源文件与 .png 导出图）"],
    ], widths=[5.0, 9.6])
    para(doc, "另外录制了 3 分钟演示视频（1920×1080），按「启动—选词库—进入关卡—记忆—答题—攻击特效—结算—统计—陪练」"
              "的顺序完整走一遍，用于答辩时配合讲解。")


def build_conclusion(doc: Document) -> None:
    heading(doc, "四、实验体会", 1)

    heading(doc, "4.1 技术收获", 2)
    para(doc, "这次课设第一次把「课堂上的软件工程」完整走了一遍：从需求列表、用例图，到分层设计、数据库表结构，"
              "再到单元测试、打包与安装包。技术上有三点体会最深：一是设备相关的代码必须做抽象，"
              "FocusProvider 让摄像头、脑电、模拟三种数据源可以随时替换，界面与业务代码一行都不用改；"
              "二是「可解释」比「聪明」更重要，规则型智能体虽然简单，但每条决策都有触发条件和理由，"
              "答辩时能讲清楚为什么放行、为什么让休息；三是打包与运行环境本身就是需求的一部分，"
              "中文路径导致 Haar 模型加载失败这个缺陷，只有在真正交付 exe 时才会暴露。")

    heading(doc, "4.2 工程方法收获", 2)
    para(doc, "分工上我们按模块边界而不是按文件切分：组长负责核心玩法与设备侧，组员负责陪练智能体与音频侧，"
              "先约定 models.py 与 config.py 中的公共接口，再各自开发。版本管理使用 GitHub 分支提交，"
              "合并前必须通过 python -m unittest tests.test_core。这个过程让我们体会到「接口先行」能显著减少返工："
              "陪练智能体接入词库和专注度时，只需要读接口，不需要关心摄像头线程怎么跑。")
    para(doc, "缺陷处理也形成了固定流程：先复现（同一模型文件分别放中英文目录对比）、再定位（OpenCV 日志）、"
              "再修复（复制到 ASCII 目录并内置兜底）、最后回归（重新打包、静默安装验证），并把结论写进文档，"
              "避免同类问题重复出现。")

    heading(doc, "4.3 遇到的问题与解决", 2)
    table(doc, ["问题现象", "原因", "解决办法"], [
        ["人脸检测模型加载失败，进入关卡即回退模拟模式",
         "CascadeClassifier 使用窄字符路径，中文目录下打不开 XML",
         "把模型复制到 %LOCALAPPDATA%\\FocusWord\\models 再加载，assets 内置兜底"],
        ["升级 OpenCV 后检测完全失效",
         "OpenCV 5.x 移除了 Haar 级联分类器",
         "requirements.txt 锁定 opencv-python-headless==4.10.0.84"],
        ["演示视频里攻击特效变成白色矩形",
         "透明 Toplevel 覆盖层无法被录屏接口捕获",
         "录屏方案改为用 PIL 按轨迹逐帧合成特效"],
        ["升级安装后学习进度被覆盖",
         "安装源包含运行目录下的 data\\*.db",
         "安装脚本增加 Excludes: data\\*.db"],
    ], widths=[5.2, 5.2, 4.2])

    heading(doc, "4.4 不足与改进方向", 2)
    bullet(doc, "专注度算法仍是传统视觉方法，光照不足或戴眼镜时误判率偏高，后续可引入轻量人脸关键点模型；")
    bullet(doc, "陪练智能体是规则匹配，回答多样性有限，可在离线小模型上做本地推理；")
    bullet(doc, "排行榜使用离线样例数据，尚未接入真实服务端，多人竞争体验不完整；")
    bullet(doc, "词库释义以中文为主，缺少例句与发音跟读，后续可补充音频与语音评测。")

    heading(doc, "4.5 成员心得", 2)
    para(doc, "史泽生（组长）：作为组长，我最大的收获是要先想清楚「怎么验收」再动手写代码。"
              "摄像头专注度这条链路从采集、评分、平滑到智能体决策，中间任何一个环节出错都会表现成"
              "「卡片点不动」，只有把日志和可解释的决策理由做出来，才能快速定位问题。"
              "打包与安装包阶段踩的中文路径坑也让我意识到，交付质量取决于最薄弱的一环，而不是功能列表有多长。")
    para(doc, "陈子豪：我负责陪练智能体与音效部分。把「聊得下去」拆成意图识别、槽位与回复模板之后，"
              "离线规则也能做出比较自然的对话；音效则让我体会到细节对体验的影响——同样是答对，"
              "加上攻击音效与命中抖动，反馈会明显更「实」。联调时我们通过统一接口和固定回归用例，"
              "减少了互相等待的时间。")

    heading(doc, "4.6 小结", 2)
    para(doc, "本项目完成了一个可运行、可安装、可演示的专注度单词闯关游戏：7 个词库共 350 关、三种专注度数据源、"
              "完整的闯关与复习闭环、可解释的专注教练智能体与离线陪练、19 个通过的单元测试，"
              "并交付了目录版、安装包、课程设计报告、UML 图与演示视频。通过这次课设，"
              "我们把需求分析、设计、实现、测试与交付串成了一条完整的工程链路，也为后续迭代打下了基础。")


# ---------------------------------------------------------------------- 主流程
def main() -> None:
    doc = Document(str(TEMPLATE))
    fill_cover(doc)

    review_table = doc.tables[2]
    for _ in range(2):                       # 删除「参考提纲」大框与空行，保留批阅意见与成绩评定
        review_table._tbl.remove(review_table.rows[0]._tr)
    note = next(p for p in doc.paragraphs if p.text.strip().startswith("注："))

    brk = doc.add_paragraph()
    brk.add_run().add_break(WD_BREAK.PAGE)

    build_intro(doc)
    build_impl(doc)
    build_result(doc)
    build_conclusion(doc)

    body = doc.element.body
    body.append(review_table._tbl)           # 批阅表移到正文之后
    body.append(note._p)                     # 注释保持在最后

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print(f"已生成: {OUT}")


if __name__ == "__main__":
    main()
