"""生成课程设计报告（docx），内容与代码实现保持一致。

用法:
    python tools/build_report.py
输出:
    docs/软件工程设计报告.docx
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
UML = DOCS / "uml"
SHOTS = DOCS / "screens"

CN_BODY = "宋体"
CN_HEAD = "黑体"
MONO = "Consolas"


# --------------------------------------------------------------------------- 基础排版
def set_run_font(run, name: str = CN_BODY, size: float = 10.5, bold: bool = False,
                 italic: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), name)


def setup_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)

    normal = doc.styles["Normal"]
    normal.font.name = CN_BODY
    normal.font.size = Pt(10.5)
    normal.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), CN_BODY)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(0)

    for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
        style = doc.styles[name]
        style.font.name = CN_HEAD
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), CN_HEAD)
        style.paragraph_format.space_before = Pt(10 if name != "Heading 1" else 14)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.2

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run()
    fld_start = OxmlElement("w:fldChar")
    fld_start.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_start)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, size=9)
    return doc


def h1(doc: Document, text: str) -> None:
    doc.add_heading(text, level=1)


def h2(doc: Document, text: str) -> None:
    doc.add_heading(text, level=2)


def h3(doc: Document, text: str) -> None:
    doc.add_heading(text, level=3)


def para(doc: Document, text: str, indent: bool = True, bold: bool = False,
         size: float = 10.5, space_after: float = 3) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.74) if indent else None
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)


def bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run(text)
    set_run_font(run, size=10.5)


def caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    set_run_font(run, size=9)


def figure(doc: Document, path: Path, text: str, max_w: float = 16.0,
           max_h: float = 18.0) -> None:
    if not path.exists():
        para(doc, f"[缺失图片] {path}", indent=False)
        return
    width, height = Image.open(path).size
    w_cm = max_w
    h_cm = w_cm * height / width
    if h_cm > max_h:
        h_cm = max_h
        w_cm = h_cm * width / height
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.add_run().add_picture(str(path), width=Cm(w_cm))
    caption(doc, text)


def table(doc: Document, headers: list[str], rows: list[list[str]],
          widths: list[float] | None = None, font_size: float = 9,
          text_align: str = "left") -> None:
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = tbl.rows[0].cells
    for idx, text in enumerate(headers):
        hdr[idx].text = ""
        p = hdr[idx].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.1
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        set_run_font(run, size=font_size, bold=True)
    for row in rows:
        cells = tbl.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].text = ""
            p = cells[idx].paragraphs[0]
            if text_align == "center":
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(value))
            set_run_font(run, size=font_size)
    for row in tbl.rows:
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
    if widths:
        for row in tbl.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Cm(width)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.line_spacing = 1.0
    spacer_run = spacer.add_run(" ")
    spacer_run.font.size = Pt(2)


def code_block(doc: Document, text: str) -> None:
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.5)
        run = p.add_run(line if line else " ")
        set_run_font(run, name=MONO, size=8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def page_break(doc: Document) -> None:
    """把分页符附加到最后一个段落，避免产生只有分页符的空白页。"""
    if doc.paragraphs:
        doc.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)
    else:
        doc.add_page_break()


def add_toc(doc: Document) -> None:
    para(doc, "目录（在 Word 中右键「更新域」可生成页码）", indent=False, bold=True)
    p = doc.add_paragraph()
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "（此处为目录域）"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for node in (fld_begin, instr, fld_sep, placeholder, fld_end):
        run._r.append(node)


# --------------------------------------------------------------------------- 封面
def cover(doc: Document) -> None:
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("《软件工程》课程设计报告")
    set_run_font(run, name=CN_HEAD, size=26, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    run = p.add_run("基于专注度的单词记忆闯关游戏")
    set_run_font(run, name=CN_HEAD, size=18, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("FocusWord：以专注度为通关条件的单词记忆游戏")
    set_run_font(run, size=11)

    for _ in range(4):
        doc.add_paragraph()

    rows = [
        ("课程名称", "软件工程"),
        ("设计题目", "第 7 题  基于专注度的单词记忆闯关游戏"),
        ("技术路线", "Python 3.13 + Tkinter + OpenCV + SQLite"),
        ("姓名 / 学号", "史泽生  202500601007"),
        ("班级", "物联网一班"),
        ("指导教师", "（待补）"),
    ]
    tbl = doc.add_table(rows=0, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for key, value in rows:
        cells = tbl.add_row().cells
        p0 = cells[0].paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r0 = p0.add_run(f"{key}：")
        set_run_font(r0, size=12, bold=True)
        p1 = cells[1].paragraphs[0]
        r1 = p1.add_run(value)
        set_run_font(r1, size=12)
        cells[0].width = Cm(4)
        cells[1].width = Cm(10)

    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("2026 年 12 月")
    set_run_font(run, size=12)
    page_break(doc)


def abstract(doc: Document) -> None:
    h1(doc, "摘要")
    para(doc,
         "背单词软件普遍存在「注意力涣散也能点过」的问题，记忆编码效率低。本项目把「保持专注」"
         "设计为通关条件，实现了一款可在 Windows 上直接运行的单词记忆闯关游戏。程序通过前置摄像头"
         "检测人脸朝向与眨眼频率，或通过脑电设备读取 α/β/θ 频段功率，实时计算 0~100 的专注度指数；"
         "专注度达到阈值后卡片才能翻开与作答，低于阈值卡片变暗并扣除生命值。系统包含 11 380 个词条、"
         "7 个词库、每个词库 50 关，配合生命值、提示/跳过/复活道具、三星评级、成就、排行榜与"
         "艾宾浩斯复习调度，形成「背—测—复习」闭环。项目还提供完全离线的单词陪练聊天智能体，"
         "支持查词、出题、造句与学习建议，并为闯关加入开始/攻击/结束音效与循环背景音乐。")
    para(doc,
         "软件采用纯面向对象设计：以抽象类 FocusProvider 统一摄像头、脑电与模拟三种专注度来源，"
         "以 GameSession 状态机承载闯关流程，以规则型智能体 FocusCoachAgent 完成专注解锁、休息干预、"
         "人脸丢失、疲劳检测与结算奖励五类决策，另实现基于意图识别的离线聊天智能体 ChatBot；"
         "所有学习数据持久化到 SQLite。系统通过了 19 个单元测试与 10 个页面的冒烟测试，"
         "两个智能体的行为均符合预期。")
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    run = p.add_run("关键词：")
    set_run_font(run, bold=True)
    run = p.add_run("专注度检测；单词记忆；游戏化学习；规则型智能体；离线聊天；艾宾浩斯遗忘曲线；面向对象")
    set_run_font(run)
    page_break(doc)

    add_toc(doc)
    page_break(doc)


# --------------------------------------------------------------------------- 章节内容
def chapter_1(doc: Document) -> None:
    h1(doc, "1 面向对象基本概念")
    h2(doc, "1.1 类与对象")
    para(doc,
         "系统把现实问题拆分为若干职责单一的类。词条抽象为 Word（单词、音标、释义、所属词库、词频）；"
         "用户抽象为 UserProfile（专注模式、阈值、金币、连续打卡）；一次闯关抽象为 GameSession；"
         "记忆卡片抽象为 CardState（复习阶段、到期日期、答对/答错次数）。界面层把每个页面抽象为"
         "BasePage 的子类，数据访问集中到 Database，词库与分关逻辑集中到 WordBank。"
         "这些类在运行期被实例化为对象，对象之间通过方法调用协作，而不是共享全局变量。")
    h2(doc, "1.2 封装")
    para(doc,
         "类对外只暴露必要的方法：GameSession 暴露 reveal_memorize()、answer()、use_hint()、finish()，"
         "内部维护题目队列、生命值、连击与计分细节；FocusCoachAgent 只暴露 evaluate(context) 与"
         "should_emit(decision, now)，规则实现全部私有。数据库表结构与 SQL 被封装在 Database 内部，"
         "界面层不出现任何 SQL 语句，替换存储实现时只需改一个类。专注度来源的线程、摄像头句柄、"
         "指数平滑状态也都被封装在 CameraFocusDetector 内部，UI 只拿到 FocusReading 值对象。")
    h2(doc, "1.3 继承与多态")
    para(doc,
         "专注度来源使用抽象基类 FocusProvider 定义 start()/stop()/read() 协议，"
         "CameraFocusDetector、EEGFocusDetector、SimulatedFocusDetector 分别实现。界面只依赖抽象类型，"
         "运行期注入不同子类即可切换模式，新增设备无需修改游戏逻辑。页面层同理：BasePage 负责"
         "通用头部与卡片样式，HomePage、LevelMapPage、GamePage 等子类实现 build()，"
         "主窗口用 show(name, **kwargs) 完成页面切换。")
    h2(doc, "1.4 设计原则")
    table(doc, ["原则", "在本项目中的体现"], [
        ["单一职责", "词库只负责取词与干扰项，调度器只负责复习日期，会话只负责闯关流程，界面只负责渲染与输入。"],
        ["开闭原则", "新增词库只需改配置与词库文件；新增专注模式只需继承 FocusProvider 并注册工厂方法。"],
        ["里氏替换", "三种 FocusProvider 子类可在任意位置替换使用，GameSession 不感知具体实现。"],
        ["依赖倒置", "业务层依赖 FocusProvider、WordBank 等抽象/门面，而不是依赖 Tkinter 控件或摄像头 API。"],
        ["组合优于继承", "页面通过组合按钮、进度条、图表控件搭建，避免深层继承；GameSession 组合调度器、智能体与数据库。"],
    ], widths=[3.2, 12.4])
    h2(doc, "1.5 小组分工")
    table(doc, ["成员", "主要工作"], [
        ["史泽生",
         "需求分析与总体设计；三种专注度来源（摄像头/脑电/模拟）；闯关与背测流程、关卡地图、复习、"
         "统计、成就、排行；数据库设计；过程特效；打包与安装包；测试与报告统稿。"],
        ["陈子豪",
         "离线单词陪练聊天智能体（chatbot.py、陪练页面、快捷跳转）；开始/攻击/结束音效与循环背景音乐"
         "（winsound + MCI 双通道）；设置页提示音联动；聊天功能冒烟测试。"],
    ], widths=[2.4, 13.6], font_size=8.8)
    para(doc,
         "两人共同参与联调与验收测试：陈子豪完成聊天与音频模块后，由史泽生接入主界面、设置开关与"
         "安装包流程，并一起完成回归测试。")


def chapter_2(doc: Document) -> None:
    h1(doc, "2 面向对象编程语言基础")
    h2(doc, "2.1 语言与运行环境")
    para(doc,
         "课程允许 Java/Kotlin/Dart/Swift/C#/C++/Python，本项目选择 Python 3.13。原因有三："
         "第一，OpenCV 的 Python 绑定成熟，摄像头采集与人脸检测代码量小；第二，Tkinter 为标准库，"
         "无需安装 Qt 等大型 UI 依赖，助教与同学装完依赖即可运行；第三，sqlite3 内置，"
         "方便实现单机持久化。项目全部使用类与对象组织代码，未使用面向过程式的脚本堆叠。")
    h2(doc, "2.2 关键语言特性")
    table(doc, ["特性", "用途", "示例位置"], [
        ["@dataclass", "定义 Word、CardState、AgentContext 等值对象，自动生成初始化与比较", "wordfocus/models.py"],
        ["ABC / @abstractmethod", "定义 FocusProvider 抽象接口", "wordfocus/focus/base.py"],
        ["类型标注", "函数签名与返回值声明，便于静态检查与阅读", "全部模块"],
        ["threading.Event", "摄像头采集线程的安全停止信号", "wordfocus/focus/camera.py"],
        ["Tkinter after", "UI 单线程定时轮询专注度，避免跨线程操作控件", "wordfocus/ui/pages/game.py"],
        ["sqlite3", "参数化 SQL、事务提交、唯一键冲突更新", "wordfocus/db.py"],
        ["Pillow ImageTk", "把 OpenCV 的 RGB 数组显示到 Tkinter 画布", "wordfocus/ui/pages/game.py"],
    ], widths=[4.0, 9.6, 4.0])
    h2(doc, "2.3 代码规范")
    para(doc,
         "遵循 PEP 8：模块小写下划线、类名大驼峰、常量全大写；每个模块顶部写职责说明，"
         "复杂算法（专注度评分、优先级仲裁）写「为什么」注释；公共方法带类型标注；"
         "异常只捕获可预期的情况（摄像头不可用、文件缺失、数据库冲突），其余异常交由上层暴露。"
         "界面文案统一使用中文，代码标识符使用英文，避免拼音命名。")


def chapter_3(doc: Document) -> None:
    h1(doc, "3 开发工具与项目管理")
    h2(doc, "3.1 开发工具")
    table(doc, ["工具", "版本/说明", "用途"], [
        ["Python", "3.13", "运行环境"],
        ["OpenCV (headless)", "4.10.0.84", "摄像头采集、Haar 人脸/眼睛检测；5.x 已移除级联分类器"],
        ["Pillow", "10.x 以上", "截图、界面图像显示"],
        ["Tkinter", "Python 标准库", "桌面界面"],
        ["SQLite", "Python 内置 sqlite3", "本地持久化"],
        ["PlantUML", "在线渲染 + .puml 源文件", "用例图、类图、顺序图"],
        ["unittest", "标准库", "单元测试"],
        ["Git / GitHub", "—", "版本管理与协作"],
    ], widths=[4.2, 5.4, 7.6], font_size=9)
    h2(doc, "3.2 项目组织")
    table(doc, ["目录", "职责"], [
        ["wordfocus/models.py", "领域模型，无第三方依赖"],
        ["wordfocus/config.py", "词库、关卡、阈值、道具、复习间隔等常量"],
        ["wordfocus/db.py", "SQLite 门面，10 张表的读写"],
        ["wordfocus/wordbank.py", "词库加载、50 关切分、干扰项生成"],
        ["wordfocus/scheduler.py", "艾宾浩斯复习调度"],
        ["wordfocus/game.py", "闯关状态机"],
        ["wordfocus/focus/", "专注度设备与规则智能体"],
        ["wordfocus/ui/", "主窗口、主题、控件、9 个页面"],
        ["data/words.json", "词库数据（ECDICT 构建）"],
        ["tools/", "词库构建、UML 渲染、界面冒烟测试脚本"],
        ["tests/", "单元测试"],
        ["docs/", "UML、截图、课程设计报告"],
    ], widths=[5.2, 11.0], font_size=9)
    h2(doc, "3.3 版本管理与协作")
    para(doc,
         "仓库使用 main + 功能分支的方式管理：main 始终保持可运行；新功能在 feat/* 分支开发，"
         "修复在 fix/* 分支进行。提交信息采用「类型: 说明」格式，例如 feat: 增加脑电模式、"
         "fix: 修复答题反馈重复渲染。README 中写明了运行方式、目录结构、智能体规则、数据库表、"
         "协作约定与常见问题，保证组员可以独立接手模块。")
    h2(doc, "3.4 开发过程")
    para(doc,
         "实施顺序为：需求与指标拆解 → 词库构建 → 领域模型与数据库 → 复习调度与智能体 → "
         "闯关状态机 → 界面与交互 → 单元测试与冒烟测试 → UML 与报告。每一阶段都保留可运行状态，"
         "例如先做模拟模式完成全部游戏逻辑，再接入摄像头，降低调试耦合。")


def chapter_4(doc: Document) -> None:
    h1(doc, "4 需求分析")
    h2(doc, "4.1 设计背景与目标")
    para(doc,
         "传统背单词软件多为「看词选义」的机械点击，注意力涣散时同样能点过，记忆效率很低。"
         "研究显示专注状态下的记忆编码效率显著高于分心状态。本项目的目标是把「保持专注」变成"
         "可见、可执行的通关条件：摄像头或脑电设备实时给出专注度，只有达标才能翻卡与作答；"
         "再用生命值、道具、勋章与排行榜提升持续性，用遗忘曲线保证长期记忆。")
    h2(doc, "4.2 功能需求")
    table(doc, ["编号", "模块", "需求描述"], [
        ["F1", "词库关卡", "7 个词库，按词频与难度分 50 关，默认每关 20 词，可切换为 50 词"],
        ["F2", "专注度检测", "摄像头模式（人脸朝向 + 眨眼频率）或脑电模式，实时显示 0~100 指数"],
        ["F3", "翻卡机制", "专注度 ≥ 阈值才可点击；低于阈值卡片变暗，点击扣一颗心"],
        ["F4", "测试与计分", "四选一答题，答对计分并累计连击，答错扣心并重新入队"],
        ["F5", "生命与道具", "共 3 颗心；提示、跳过、复活三种道具，数量持久化并可购买"],
        ["F6", "游戏化", "三星评级、金币、连续打卡、成就、好友/全局排行榜"],
        ["F7", "遗忘曲线复习", "按 1/2/4/7/15/30 天安排复习，答错回到次日并重新入队"],
        ["F8", "学习统计", "累计词数、正确率、专注度趋势、每日时长、词库进度"],
        ["F9", "智能体", "专注解锁、休息干预、人脸丢失、疲劳检测、结算奖励，决策可解释"],
        ["F10", "设置与数据", "切换专注模式、阈值、词量；导出 CSV；重置数据"],
        ["F11", "单词陪练", "离线聊天智能体：查词、考我、造句、学习建议、帮助，支持跳转复习/闯关"],
        ["F12", "音效与音乐", "开始、攻击（两段随机）、结束音效与循环背景音乐，受「提示音」开关控制"],
    ], widths=[1.4, 3.2, 11.6])
    h2(doc, "4.3 用例描述：开始闯关")
    table(doc, ["项目", "内容"], [
        ["参与者", "学习者、摄像头/脑电设备、专注教练智能体"],
        ["前置条件", "已完成用户初始化；当前关卡已解锁；专注度数据源可用"],
        ["主流程", "1. 学习者选择词库与关卡；2. 系统加载词表并创建会话；3. 进入记忆阶段，"
                  "专注达标后翻卡；4. 每 5 词一组进入测试；5. 答题判定、扣心或计分；"
                  "6. 全部完成进入结算，写入进度、统计与成就"],
        ["异常流程", "a. 摄像头不可用：自动切换模拟模式并提示；b. 专注度不足仍点击：扣一颗心；"
                    "c. 生命值归零：进入失败结算，可使用复活道具；d. 强退：失败场次仍写入统计"],
        ["后置条件", "关卡星级、金币、每日统计、复习卡片按规则更新"],
    ], widths=[3.0, 13.0])
    h2(doc, "4.4 非功能需求")
    bullet(doc, "性能：专注度刷新周期 120 ms，满足「≤1 s」；单次决策耗时小于 1 ms；应用冷启动约 1~2 s。")
    bullet(doc, "可靠性：设备缺失、词库为空、数据库异常均可降级或提示；退出时保存失败场次。")
    bullet(doc, "易用性：手机竖屏布局，主操作在拇指区域；每个专注状态都有明确文案。")
    bullet(doc, "隐私：摄像头画面只在本机内存中处理，不落盘、不上传；学习数据全部存于本地 SQLite。")
    h2(doc, "4.5 设计要求对照")
    table(doc, ["设计要求", "实现情况", "验证方式"], [
        ["四六级/考研/雅思/托福 ≥ 8000 词", "去重覆盖 10 629 词，总词条 11 380", "测试 test_coverage_over_8000"],
        ["摄像头或脑电两种专注度模式", "另加模拟模式，共三种", "设置页切换，摄像头缺失自动回退"],
        ["50 关 × 每关 50 词", "固定 50 关；默认 20 词（设计内容），设置中可切 50 词", "设置页切换，关卡地图实时反映"],
        ["复习提醒走通知栏", "桌面右下角通知浮窗 + 应用内提示 + 提示音", "设置页「发送一条复习提醒」"],
        ["排行榜支持好友与全局", "好友榜 / 全局榜两个页签，内置离线样例数据", "排行榜页面"],
        ["进度云端同步（可选登录）", "本地账号 + 模拟同步，预留替换点", "我的 - 账号与同步"],
    ], widths=[5.2, 8.6, 5.2], font_size=8.8)
    para(doc,
         "需要说明的是，题目「设计内容」写每关 20 词、「设计要求」写每关 50 词，二者存在冲突。"
         "本项目以 20 词为默认值（一轮闯关节奏更合理），并在设置中提供 50 词选项以覆盖要求；"
         "由于 7 个词库每个都超过 1000 词，50 关的切分不受影响。排行榜与云同步在无服务器条件下"
         "采用离线样例与本地模拟，接口按真实服务的数据结构设计，替换数据源即可上线。")
    h2(doc, "4.6 用例描述：单词陪练")
    table(doc, ["项目", "内容"], [
        ["参与者", "学习者、单词陪练智能体"],
        ["前置条件", "已选择词库；陪练页可离线使用"],
        ["主流程", "1. 学习者输入单词或「考我」「造句」「学习建议」；2. 智能体识别意图；"
                  "3. 查词返回音标、释义、词库与词频，出题返回中文释义与首字母提示；"
                  "4. 学习者作答或继续提问；5. 建议类回复附带「去复习/去闯关」快捷按钮"],
        ["异常流程", "a. 未识别：提示可用的四类指令；b. 词库无此词：提示换词或换词库；"
                    "c. 答题中想退出：输入「跳过」；d. 离线环境：全部功能仍可用"],
        ["后置条件", "聊天不修改学习数据；快捷跳转进入对应页面"],
    ], widths=[3.0, 13.0])


def chapter_5(doc: Document) -> None:
    h1(doc, "5 UML 系统建模")
    para(doc,
         "按照课程要求给出用例图、类图与顺序图。源文件位于 docs/uml/，使用 PlantUML 编写，"
         "可直接修改并重新渲染（python tools/render_uml.py）。")
    h2(doc, "5.1 用例图")
    figure(doc, UML / "usecase.png", "图 5-1 学习者用例图", max_w=9.5)
    figure(doc, UML / "usecase_agent.png", "图 5-2 设备与智能体参与的用例", max_w=15.5)
    para(doc,
         "学习者完成选择关卡、翻卡、答题、使用道具、复习、查看统计等操作；摄像头/脑电设备为系统"
         "提供专注度数据；专注教练智能体根据专注度与答题状态给出解锁、休息与复习建议；"
         "单词陪练智能体在学习者主动提问时完成查词、出题与学习建议。")
    h2(doc, "5.2 类图")
    figure(doc, UML / "class_business.png", "图 5-3 核心业务类图", max_w=15.5)
    figure(doc, UML / "class_device.png", "图 5-4 专注度设备与智能体类图", max_w=15.5)
    para(doc,
         "GameSession 组合 Question，依赖 WordBank、ReviewScheduler、FocusCoachAgent 与 Database；"
         "FocusProvider 为抽象类，三个子类实现不同的数据来源；ChatPage 组合 ChatBot，ChatBot 只依赖"
         "WordBank 与只读的学习上下文，不直接操作界面与数据库。完整版类图（包含 UI 与全部模型）"
         "见 docs/uml/class.png 与 class.puml。")
    h2(doc, "5.3 顺序图")
    figure(doc, UML / "sequence_game.png", "图 5-5 一次闯关的顺序图", max_w=15.0,
           max_h=22.0)
    figure(doc, UML / "sequence_review.png", "图 5-6 复习调度顺序图", max_w=15.5)
    figure(doc, UML / "sequence_agent.png", "图 5-7 智能体感知—决策—执行顺序图", max_w=15.5)


def chapter_6(doc: Document) -> None:
    h1(doc, "6 数据库设计")
    h2(doc, "6.1 设计思路")
    para(doc,
         "数据分为四类：用户与设置（users）、学习进度（progress、cards）、过程记录（sessions、answers、"
         "daily、agent_log）、游戏化数据（achievements、inventory、leaderboard）。"
         "词库作为静态资源保存在 JSON 中，不进入数据库，避免每次启动导入上万条记录；"
         "复习状态以「用户 + 单词」为唯一键，答对晋级、答错重置。所有时间使用 ISO 字符串，"
         "便于 SQLite 的日期比较与按日聚合。")
    h2(doc, "6.2 表结构")
    table(doc, ["表名", "主要字段", "说明"], [
        ["users", "id, name, focus_mode, focus_threshold, level_word_count, coins, streak_days, last_study_date", "用户档案与设置"],
        ["progress", "user_id, bank, level_no, stars, best_score, best_accuracy", "关卡星级，主键三元组"],
        ["cards", "user_id, word, bank, stage, due_date, right_count, wrong_count", "单词复习状态"],
        ["sessions", "id, kind, bank, level_no, seconds, answered, correct, score, avg_focus, max_combo, stars", "每次闯关/复习汇总"],
        ["answers", "session_id, word, correct, focus, ts", "逐题记录，用于专注分布统计"],
        ["daily", "user_id, day, words, seconds, answered, correct, focus_sum, focus_n", "按日聚合，支撑趋势图"],
        ["achievements", "user_id, code, unlocked_at, progress", "成就进度"],
        ["inventory", "user_id, item, count", "道具数量"],
        ["agent_log", "user_id, session_id, rule, action, reason, focus, message", "智能体决策日志"],
        ["leaderboard", "name, scope, weekly_score", "离线榜单样例（好友/全局）"],
    ], widths=[3.0, 10.2, 3.4], font_size=8.6)
    para(doc, "核心建表语句（节选）：")
    code_block(doc, """
CREATE TABLE cards(
    user_id INTEGER NOT NULL,
    word    TEXT NOT NULL,
    bank    TEXT NOT NULL,
    stage   INTEGER NOT NULL DEFAULT 0,
    due_date TEXT,
    last_result INTEGER,
    right_count INTEGER NOT NULL DEFAULT 0,
    wrong_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT,
    PRIMARY KEY(user_id, word)
);
CREATE TABLE agent_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    session_id INTEGER,
    ts TEXT, rule TEXT, action TEXT, reason TEXT, focus REAL, message TEXT
);
""")
    h2(doc, "6.3 持久化策略")
    bullet(doc, "每次作答立即写 answers 与 cards；会话结束写 sessions、daily 并更新 users、progress。")
    bullet(doc, "写入使用参数化 SQL 与上下文提交，避免注入；唯一键冲突使用 ON CONFLICT 更新。")
    bullet(doc, "所有写操作都在 UI 主线程完成，避免 SQLite 多线程写锁问题。")
    bullet(doc, "数据文件固定在 data/focusword.db，重置操作按表清理，不删除库文件。")
    bullet(doc, "导出 CSV 使用 utf-8-sig，Excel 直接打开不乱码。")


def chapter_7(doc: Document) -> None:
    h1(doc, "7 核心类与软件架构设计")
    h2(doc, "7.1 分层架构")
    code_block(doc, """
UI 层        FocusWordApp / 10 个 Page（含陪练）/ widgets / theme
   │ 事件与专注度轮询
业务层       GameSession（状态机） + AchievementEngine
   │ 依赖抽象
算法与数据   ReviewScheduler / WordBank / Database(SQLite)
   │ 读取状态
设备层       FocusProvider → Camera / EEG / Simulated
              ↑ FocusReading
智能体       FocusCoachAgent → AgentDecision
聊天智能体   ChatBot → ChatReply（查词/出题/造句/建议）
""")
    para(doc,
         "依赖方向自上而下，设备层与智能体通过值对象（FocusReading、AgentContext、AgentDecision）"
         "与业务层通信，不反向引用界面，因此核心逻辑可以在无窗口环境下用单元测试验证。")
    h2(doc, "7.2 核心类职责")
    table(doc, ["类", "职责", "关键方法"], [
        ["GameSession", "闯关状态机：记忆/测试/失败/结算、生命、道具、计分、落库", "reveal_memorize、answer、update_focus、finish"],
        ["FocusCoachAgent", "规则型智能体，输出可解释决策", "evaluate、should_emit"],
        ["ChatBot", "离线聊天智能体：意图识别、查词、出题、造句、学习建议", "reply、_new_quiz、_answer_quiz"],
        ["CameraFocusDetector", "人脸朝向、眨眼频率、专注度平滑", "start、read、_analyse"],
        ["EEGFocusDetector", "频段功率聚合与外部数据桥接", "read、set_manual"],
        ["SimulatedFocusDetector", "无设备演示，可手动调节", "read、set_manual"],
        ["WordBank", "词库加载、按词频切关、干扰项生成", "level、distractors"],
        ["ReviewScheduler", "艾宾浩斯间隔与到期计算", "on_correct、on_wrong、next_due"],
        ["AchievementEngine", "成就指标计算与解锁", "evaluate、snapshot"],
        ["Database", "全部持久化操作的门面", "save_card、due_cards、finish_session"],
        ["FocusWordApp", "主窗口、路由、导航、通知、设备生命周期", "show、create_focus_provider"],
    ], widths=[4.0, 8.4, 4.2], font_size=8.8)
    h2(doc, "7.3 设计模式")
    table(doc, ["模式", "应用位置", "作用"], [
        ["策略", "FocusProvider 的三种实现；ReviewScheduler 可替换间隔", "运行时切换算法"],
        ["状态", "GameSession.phase（memorize/quiz/failed/result）", "约束非法操作"],
        ["模板方法", "BasePage.build() 由子类实现，父类统一框架", "复用页面骨架"],
        ["门面", "Database 封装 SQL；StatsService 聚合统计", "降低耦合"],
        ["工厂", "FocusWordApp.create_focus_provider(mode)", "统一创建与降级"],
        ["观察者式轮询", "界面 after(120) 读取设备与智能体状态", "设备线程与 UI 解耦"],
        ["状态机（对话）", "ChatBot 的「待答题」状态", "答题期间所有输入按答案处理"],
    ], widths=[3.4, 9.2, 4.0], font_size=8.8)
    h2(doc, "7.4 对象协作")
    para(doc,
         "界面每 120 ms 读取一次 FocusReading，交给 GameSession 更新连续低专注时长与平均专注；"
         "GameSession 组装 AgentContext 调用智能体，得到 allow/action/message，界面据此控制卡片"
         "明暗与休息弹窗。用户翻卡时，GameSession 只检查当前决策的 allow，不重复计算专注度；"
         "答错时同时更新生命值、复习调度与题目队列，保证「扣心、重排、复习」三件事原子地发生在"
         "同一次 answer() 调用中。陪练页则把输入交给 ChatBot，ChatBot 先判断是否处于「待答题」状态，"
         "再按帮助/出题/建议/造句/查词的优先级识别意图，返回 ChatReply；页面只负责渲染气泡、"
         "滚动到底部并处理回复附带的路由动作。")


def chapter_8(doc: Document) -> None:
    h1(doc, "8 界面设计与实现")
    h2(doc, "8.1 设计原则")
    para(doc,
         "界面按手机竖屏 440×880 设计，贴近安卓交互；配色为纸白底、墨色文字、墨绿主色，"
         "仅用少量暖金与暗红强调星级和生命，不使用渐变、阴影和大面积色块；"
         "标题只做字号与字重区分，不额外加装饰线，保证投影与黑白打印都清晰。"
         "所有控件由 Canvas 自绘圆角矩形实现，避免 Windows 原生按钮的灰色边框破坏整体风格。")
    h2(doc, "8.2 页面清单")
    table(doc, ["页面", "主要内容"], [
        ["首页", "今日数据、智能体提示、继续闯关、词库切换、复习/成就/排行入口"],
        ["关卡地图", "7 个词库页签、50 关网格、解锁与三星状态、通关进度"],
        ["闯关", "专注度面板（预览/分数/进度条/智能体提示）、记忆卡、四选一、生命与道具"],
        ["复习中心", "到期与逾期数量、复习规则、到期词列表、开始复习"],
        ["统计", "四项累计指标、正确率/专注度折线图、每日时长柱状图、词库进度"],
        ["成就", "10 个徽章、进度条与解锁状态"],
        ["排行榜", "好友榜/全局榜、我的排名、离线数据说明"],
        ["我的", "档案、道具商店、成就/排行/设置入口、账号与同步"],
        ["设置", "专注模式、阈值、每关词量、提示音、提醒测试、导出、智能体日志、重置"],
        ["单词陪练", "消息气泡、快捷短语与底部输入框；离线查词、出题、造句、学习建议"],
    ], widths=[3.2, 12.8])
    h2(doc, "8.3 主要界面")
    figure(doc, SHOTS / "01_home.png", "图 8-1 首页", max_w=6.6)
    fig_row = doc.add_table(rows=1, cols=2)
    fig_row.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (name, text) in enumerate((("03_game_memorize.png", "图 8-2 记忆阶段"),
                                        ("05_game_quiz.png", "图 8-3 测试阶段"))):
        cell = fig_row.rows[0].cells[idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(SHOTS / name), width=Cm(7.4))
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p2.add_run(text)
        set_run_font(run, size=9)
    figure(doc, SHOTS / "07_game_result.png", "图 8-4 结算页", max_w=6.6)
    figure(doc, SHOTS / "08_stats.png", "图 8-5 学习统计", max_w=6.6)
    figure(doc, SHOTS / "06b_battle.png", "图 8-6 答对单词时的攻击特效", max_w=6.6)
    figure(doc, SHOTS / "21_chat_quiz.png", "图 8-7 单词陪练（查词与出题）", max_w=6.6)
    h2(doc, "8.4 关键交互")
    bullet(doc, "专注度面板：左侧为摄像头预览或模拟滑杆，右侧为大号分数、状态文案、进度条与智能体决策。")
    bullet(doc, "翻卡：Canvas 分 8 帧做横向缩放动画，中点切换正反面内容；未达标时卡片填充变灰并显示提示。")
    bullet(doc, "扣心：专注不足时点击卡片或选项触发 try_distraction_penalty()，3 秒冷却，避免瞬间扣光。")
    bullet(doc, "答题反馈：正确项描绿、错选项描红，显示完整正确释义，并提示该词是否重新入队。")
    bullet(doc, "休息浮层：智能体判定连续分心时弹出 20 秒呼吸倒计时，可跳过，结束后重置低专注计时。")
    bullet(doc, "过程特效：进入关卡时「开始」图由小放大；每答对一个单词，左上人物向右下人物发出的"
                "火焰特效按 t² 加速飞行并产生命中闪光；结算时「结束」图放大到略超出软件窗口。"
                "动画分别播放 start、attack1/attack2（随机）、end 音效，循环播放 bgm.mp3，"
                "可在设置页统一关闭。")
    bullet(doc, "单词陪练：用户消息靠右、智能体消息靠左；输入框固定在底部，回车发送；"
                "「考我」进入待答题状态，回答后给出对错与完整释义；「学习建议」附带跳转按钮。")
    bullet(doc, "结算：星级、得分、正确率、平均专注、最高连击、用时、金币与新成就，支持下一关/重练/返回。")


def chapter_9(doc: Document) -> None:
    h1(doc, "9 主程序设计与实现")
    h2(doc, "9.1 启动流程")
    para(doc,
         "main.py 解析 --user 参数后创建 FocusWordApp。构造函数依次初始化 SQLite 数据库、"
         "默认用户与道具、词库、统计服务、复习调度器、智能体与成就引擎，构建主容器与底部导航，"
         "启动循环背景音乐，显示首页，并在 2.5 秒后开始复习提醒检查（此后每 60 秒一次）。关闭窗口时先停止摄像头线程，"
         "再关闭数据库连接并释放音频设备。")
    h2(doc, "9.2 页面路由")
    para(doc,
         "所有页面继承 BasePage，主窗口按名称查表创建页面并 pack 到容器中；切换时销毁旧页面，"
         "从而释放摄像头与定时器。进入闯关页时隐藏底部导航；返回时恢复。页面只依赖 app 暴露的"
         "数据库、词库、统计、成就与设备工厂，不直接互相引用。陪练页只额外依赖当前词库，"
         "不需要网络与数据库写入，因此可以离线独立演示。")
    h2(doc, "9.3 线程模型")
    table(doc, ["线程", "职责", "注意点"], [
        ["主线程（Tk）", "界面渲染、事件响应、专注度轮询、数据库读写", "所有控件操作只在主线程"],
        ["摄像头线程", "按帧读取、检测、计算专注度，写入线程安全的最新结果", "不触碰 Tk 控件"],
        ["定时器（after）", "120 ms 轮询、休息倒计时、复习提醒", "页面销毁时取消，避免回调操作已销毁控件"],
    ], widths=[3.4, 9.4, 4.0], font_size=8.8)
    h2(doc, "9.4 异常与降级")
    bullet(doc, "摄像头打不开或读取失败：抛出 FocusUnavailable，由 app 捕获并切换到模拟模式，界面提示原因。")
    bullet(doc, "词库为空或关卡词量不足：页面提示并禁止开始，避免空会话。")
    bullet(doc, "数据库操作失败：启动阶段直接报错退出；运行期捕获后提示，不破坏已有数据。")
    bullet(doc, "中途退出或窗口关闭：把未完成的失败场次写入统计，保证学习时长与正确率不丢。")
    h2(doc, "9.5 音频播放")
    para(doc,
         "音效与背景音乐使用两条互不干扰的通道：短音效由 winsound 异步播放 WAV，攻击音效有"
         "attack1、attack2 两段，每次随机选择；背景音乐由 winmm 的 MCI 接口循环播放 bgm.mp3，"
         "音量压低到 30%，因此音效响起时音乐不会中断。两条通道都受用户设置中的「提示音」开关控制，"
         "关闭时立即停止背景音乐，重新打开则恢复播放。")


def chapter_10(doc: Document) -> None:
    h1(doc, "10 功能实现列表")
    table(doc, ["序号", "模块", "功能", "状态", "实现位置"], [
        ["1", "词库", "7 个词库、11 380 词条、按词频切 50 关、干扰项生成", "完成", "wordbank.py / words.json"],
        ["2", "专注检测", "摄像头人脸朝向 + 眨眼频率 + 指数平滑", "完成", "focus/camera.py"],
        ["3", "专注检测", "脑电 α/β/θ → 专注指数，支持外部数据桥接", "完成", "focus/eeg.py"],
        ["4", "专注检测", "模拟模式（滑杆 + 自动波动）", "完成", "focus/simulated.py"],
        ["5", "闯关", "翻卡门槛、扣心、3 颗心、失败与复活", "完成", "game.py / pages/game.py"],
        ["6", "闯关", "四选一、连击计分、答错重排、三星评级", "完成", "game.py"],
        ["7", "道具", "提示/跳过/复活、金币购买、数量持久化", "完成", "game.py / pages/profile.py"],
        ["8", "复习", "1/2/4/7/15/30 天调度、到期列表、重新入队", "完成", "scheduler.py / pages/review.py"],
        ["9", "游戏化", "10 个成就、连续打卡、好友/全局榜", "完成", "achievements.py / pages/ranking.py"],
        ["10", "统计", "累计词数、正确率、专注趋势、每日时长、CSV 导出", "完成", "stats.py / pages/stats.py"],
        ["11", "设置", "模式/阈值/词量切换、提醒测试、数据重置", "完成", "pages/settings.py"],
        ["12", "数据", "SQLite 10 张表持久化、失败场次补偿落库", "完成", "db.py"],
        ["13", "特效", "开始/结束图片缩放（略超出窗口）、单词攻击动画（t² 加速）及配套音效", "完成", "ui/effects.py、ui/audio.py"],
        ["14", "陪练", "离线聊天智能体：查词、考我、造句、学习建议、快捷跳转", "完成", "chatbot.py / pages/chat.py"],
        ["15", "音频", "开始/攻击（两段随机）/结束音效 + 循环背景音乐，随提示音开关启停", "完成", "ui/audio.py / assets/bgm.mp3"],
        ["16", "智能体", "规则型专注教练：专注解锁、休息干预、人脸丢失、疲劳检测、结算奖励；"
                                 "优先级仲裁、决策日志、9 条决策测试", "完成", "focus/agent.py"],
    ], widths=[1.2, 2.2, 8.0, 1.4, 5.4], font_size=8.2)


def chapter_11(doc: Document) -> None:
    h1(doc, "11 软件测试与优化")
    h2(doc, "11.1 测试环境")
    table(doc, ["项目", "配置"], [
        ["操作系统", "Windows 11"],
        ["Python", "3.13.12"],
        ["OpenCV", "4.10.0.84（headless）"],
        ["屏幕", "2560×1440，125% 缩放环境下验证过布局"],
        ["测试框架", "unittest"],
    ], widths=[4.0, 10.0], font_size=9)
    h2(doc, "11.2 单元测试")
    para(doc,
         "tests/test_core.py 共 19 个用例，覆盖词库、复习调度、智能体决策与闯关流程，"
         "运行 python -m unittest tests.test_core -v 全部通过。")
    table(doc, ["分组", "用例", "验证点"], [
        ["词库（3）", "覆盖词数、50 关切分、干扰项唯一", "词库规模与题目质量"],
        ["调度（2）", "间隔序列、答错重置", "1/2/4/7/15/30 天与重置逻辑"],
        ["智能体（9）", "解锁、警告、锁定、休息、人脸丢失、疲劳、提示建议、复活建议、满分奖励", "五条规则与推荐字段"],
        ["会话（5）", "记忆→测试全流程、答错扣心重排、门槛拦截、扣心冷却、提示道具", "状态机与道具"],
    ], widths=[3.0, 9.4, 3.6], font_size=8.8)
    h2(doc, "11.3 智能体决策正确性验证")
    table(doc, ["输入（专注度/状态）", "期望决策", "实际结果"], [
        ["focus=85，正常状态", "allow=true，unlock", "通过"],
        ["focus=62，正常状态", "allow=false，focus_warn", "通过"],
        ["focus=40，正常状态", "allow=false，focus_block", "通过"],
        ["focus=80，连续低专注 15 秒", "allow=false，rest，优先级高于解锁", "通过"],
        ["face_found=false", "allow=false，face_missing", "通过"],
        ["学习 10 分钟，眨眼 45 次/分", "action=fatigue，建议休息 60 秒", "通过"],
        ["连续答错 2 题", "recommended_item=hint", "通过"],
        ["lives=1，focus=50", "recommended_item=revive", "通过"],
        ["结算：全对且平均专注 90", "score_multiplier=1.2", "通过"],
    ], widths=[6.6, 7.0, 2.4], font_size=8.8)
    h2(doc, "11.4 界面冒烟测试")
    para(doc,
         "tools/smoke_ui.py 会自动创建窗口、切换 10 个页面、完成一关 20 词的全部记忆与答题流程，"
         "tools/smoke_chat.py 覆盖陪练页的查词、出题与学习建议三个场景；两次运行共生成 16 张截图，"
         "无异常退出，结果页显示三星、金币与新成就「连击十连」。截图见 docs/screens/。")
    h2(doc, "11.5 性能优化")
    bullet(doc, "检测降采样：人脸检测在 320×240 上进行，坐标再映射回 640×480，CPU 占用明显下降。")
    bullet(doc, "指数平滑：专注度下降快、恢复慢，避免边界抖动造成卡片反复明暗。")
    bullet(doc, "决策节流：同一决策 8 秒内只写一次数据库，减少 I/O 与日志噪声。")
    bullet(doc, "界面按需重绘：只有 allow 状态变化时才刷新卡片与选项，轮询只更新文本与进度条。")
    bullet(doc, "SQLite 批量提交：会话结束统一写 daily 与 progress，减少事务次数。")
    h2(doc, "11.6 聊天与音频验证")
    table(doc, ["输入/操作", "期望结果", "实际结果"], [
        ["输入 abandon", "返回音标、释义、所属词库与词频排名", "通过"],
        ["输入「考我」", "给出一条中文释义、首字母与长度提示", "通过"],
        ["回答正确/错误", "分别给出正确反馈或纠错并显示答案", "通过"],
        ["输入「造句 abandon」", "返回该词的用法引导与例句提示", "通过"],
        ["输入「学习建议」", "结合当前词库、正确率与到期数给出建议并附跳转按钮", "通过"],
        ["输入「跳过」", "退出当前题目，回到普通对话", "通过"],
        ["开始/攻击/结束动画", "分别播放对应音效，攻击两段随机", "通过"],
        ["设置中关闭提示音", "背景音乐与音效立即停止，重新打开后恢复", "通过"],
    ], widths=[5.2, 8.6, 2.8], font_size=8.8)
    h2(doc, "11.7 已知问题")
    bullet(doc, "眨眼检测依赖 Haar 眼睛检测，强光、眼镜反光或距离过远时会漏检，眨眼率仅作为辅助信号。")
    bullet(doc, "摄像头模式下侧脸、低头会使分数快速下降，这是有意的设计，但可能对部分用户偏严格。")
    bullet(doc, "排行榜与云同步为离线模拟，多人协作与真实账号体系尚未接入。")
    bullet(doc, "每关 20 词与课程要求的 50 词存在冲突，通过设置项兼容，未做两套独立关卡数据。")
    bullet(doc, "聊天智能体采用关键词与规则匹配，能稳定处理查词/出题/造句/建议四类指令，"
                "但对复杂自然语言（多轮上下文、自由闲聊）能力有限。")


def chapter_12(doc: Document) -> None:
    h1(doc, "12 软件部署与发布")
    h2(doc, "12.1 运行环境")
    bullet(doc, "Windows 10/11，Python 3.10 及以上（验证版本 3.13）。")
    bullet(doc, "依赖：opencv-python-headless==4.10.0.84、numpy、Pillow；Tkinter 与 sqlite3 为 Python 自带。")
    bullet(doc, "无需数据库服务、无需联网；首次运行自动创建 data/focusword.db。")
    h2(doc, "12.2 部署步骤")
    code_block(doc, """
cd 撕咬单词疯狂
python -m pip install -r requirements.txt
python main.py            # 或双击 run.bat
python main.py --user 张三  # 使用独立本地账号
""")
    para(doc,
         "run.bat 已处理中文编码（chcp 65001）与工作目录切换，双击即可启动；"
         "如果启动失败，窗口会保留错误信息便于排查。")
    h2(doc, "12.3 打包为可执行文件")
    code_block(doc, """
python -m pip install pyinstaller
python -m PyInstaller --onedir --windowed -n FocusWord ^
  --icon "assets/app.ico" ^
  --collect-data cv2 ^
  --add-data "data/words.json;data" ^
  --add-data "assets;assets" ^
  main.py
""")
    para(doc,
         "采用目录模式（onedir）打包，生成 dist/FocusWord/，包含 FocusWord.exe 与 _internal 运行库，"
         "启动时无需解压。仓库中的 build_exe.bat 完成上述打包，build_installer.bat 调用 Inno Setup "
         "生成 Windows 安装包：默认安装到当前用户目录、可自选安装位置，自动创建开始菜单与桌面快捷方式，"
         "并附带 README、设计报告与 UML 图。数据库在首次运行时生成在程序目录的 data 下。")
    h2(doc, "12.4 数据备份与迁移")
    para(doc,
         "学习数据集中在 data/focusword.db 一个文件，复制该文件即可备份或迁移；"
         "设置页可导出 CSV 供 Excel 分析。重置数据只清空表内容，不删除数据库文件。")
    h2(doc, "12.5 发布清单")
    table(doc, ["文件/目录", "说明"], [
        ["main.py、run.bat", "启动入口"],
        ["wordfocus/", "源码"],
        ["data/words.json", "词库"],
        ["requirements.txt", "依赖清单"],
        ["README.md", "运行、架构、协作说明"],
        ["docs/", "UML、截图、报告"],
        ["tests/", "单元测试"],
        ["dist/FocusWord/", "目录版可执行程序（exe + _internal）"],
        ["dist/FocusWord_Setup_1.0.0.exe", "Windows 安装包（Inno Setup，中文向导）"],
        ["assets/", "特效图片、音效与背景音乐"],
        ["installer/", "安装包脚本与简体中文语言文件"],
    ], widths=[5.0, 11.0], font_size=9)


def chapter_13(doc: Document) -> None:
    h1(doc, "13 项目总结与经验分享")
    h2(doc, "13.1 完成情况")
    para(doc,
         "项目完成了题目要求的词库关卡、专注度检测、闯关机制、游戏化系统、遗忘曲线复习与学习统计"
         "六大模块，并实现了规则型智能体专章要求的感知—决策—执行闭环；此外增加了离线单词陪练"
         "聊天智能体、过程特效与音效/背景音乐。程序可在 Windows 上直接运行或通过安装包安装，"
         "摄像头缺失时自动降级，19 个单元测试与 10 个页面的冒烟测试验证了主要流程。")
    h2(doc, "13.2 主要难点与解决")
    table(doc, ["难点", "解决思路"], [
        ["专注度分数抖动导致卡片反复变暗", "指数平滑 + 55/70 双阈值（警告区/解锁区）+ 扣心冷却"],
        ["没有脑电设备也要演示", "抽象 FocusProvider，提供模拟与桥接两种实现，接口与真机一致"],
        ["背与测的节奏", "每 5 词一组：先翻卡记忆，再立即测试，兼顾记忆编码与即时反馈"],
        ["答错后复习状态混乱", "答错统一交给 ReviewScheduler 重置，题目重新入队，状态只在一处修改"],
        ["界面与设备线程冲突", "设备线程只写最新值，Tk 主线程定时读取，不跨线程操作控件"],
    ], widths=[6.2, 9.8], font_size=8.8)
    h2(doc, "13.3 不足与改进")
    bullet(doc, "眨眼检测在复杂光照下不稳定，后续可换用 MediaPipe Face Mesh 计算眼睛纵横比（EAR）。")
    bullet(doc, "排行榜、云同步为本地模拟，接入服务端后可支持真实好友与多设备同步。")
    bullet(doc, "词库仅覆盖大纲词，缺少例句、词根词缀与发音音频，后续可接入 TTS。")
    bullet(doc, "关卡难度固定，后续可根据历史正确率与专注度做自适应抽词。")
    bullet(doc, "陪练聊天目前是关键词规则，后续可把 ChatBot.reply() 替换为大模型接口，保留离线词库兜底。")
    h2(doc, "13.4 收获")
    para(doc,
         "这次设计把课堂上的用例建模、类图、顺序图真正落到了代码：先画出对象协作，再决定类的边界，"
         "比直接写界面更省返工。智能体部分也体会到「可解释」比「复杂」更重要——规则简单，但每条决策"
         "都能在界面上说明理由，测试也能逐条覆盖。此外，把设备、业务、界面分层后，"
         "没有摄像头也能用模拟模式开发和演示，显著降低了调试成本。两人协作时按模块划分接口："
         "聊天与音频各自独立实现，再通过主窗口与设置页接入，减少了互相等待与合并冲突。")


def chapter_14(doc: Document) -> None:
    h1(doc, "14 课程回顾与拓展学习")
    para(doc,
         "课程中的需求分析、UML 建模、设计模式、测试与部署在本项目中都得到了实践。"
         "需求阶段先把「专注度」「遗忘曲线」「游戏化」拆成可验证指标；建模阶段用用例图明确参与者，"
         "用类图确定 GameSession 与设备、调度器的关系，用顺序图核对一次答题的对象调用顺序；"
         "测试阶段把智能体规则逐条写成用例，保证修改阈值后行为仍可预期。")
    para(doc,
         "后续可拓展的方向包括：接入真实 BLE 脑电头带（替换 EEGFocusDetector 的数据源即可）、"
         "使用 MediaPipe 提升人脸关键点与眨眼检测精度、引入 SM-2 或 FSRS 间隔重复算法、"
         "增加词根词缀与例句、接入云端账号与好友系统、使用 PyInstaller 打包为安装包。"
         "这些拓展都不需要推翻现有分层，只需替换对应实现类。")


def chapter_15(doc: Document) -> None:
    h1(doc, "15 参考文献")
    refs = [
        "[1] 张海藩, 牟永敏. 软件工程导论（第 6 版）[M]. 北京: 清华大学出版社, 2013.",
        "[2] Gamma E, Helm R, Johnson R, Vlissides J. 设计模式：可复用面向对象软件的基础[M]. 北京: 机械工业出版社, 2019.",
        "[3] Python Software Foundation. Python 3.13 Documentation[EB/OL]. https://docs.python.org/3/.",
        "[4] OpenCV Team. OpenCV 4.10 Documentation: Cascade Classifier[EB/OL]. https://docs.opencv.org/4.10.0/.",
        "[5] Ebbinghaus H. Memory: A Contribution to Experimental Psychology[M]. 1885.",
        "[6] skywind3000. ECDICT: Free English to Chinese Dictionary Database[EB/OL]. https://github.com/skywind3000/ECDICT.",
        "[7] PlantUML. PlantUML Language Reference Guide[EB/OL]. https://plantuml.com/.",
        "[8] 教育部考试中心. 全国大学英语四、六级考试大纲（2016 年修订版）[S]. 2016.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(ref)
        set_run_font(run, size=10)


def chapter_16(doc: Document) -> None:
    h1(doc, "16 智能体设计专章")
    h2(doc, "16.1 智能体类型与目标")
    para(doc,
         "本项目包含两个规则型（Rule-based）智能体：面向系统主动干预的「专注教练」"
         "（FocusCoachAgent）与面向用户主动提问的「单词陪练」（ChatBot）。课程及格线要求规则型"
         "智能体具备不少于 3 种不同决策分支：专注教练实现了 5 条主规则与 3 条推荐规则，并通过"
         "优先级仲裁输出唯一主决策；单词陪练实现了查词、出题、造句、建议、帮助等 6 类意图。"
         "两者都不依赖网络与大模型，决策/回复均可解释、可测试。专注教练的目标不是替代学习者做选择，"
         "而是保证「专注才能记忆」这一游戏规则被严格执行，并在分心、疲劳、连续受挫时给出可执行的干预建议。")
    table(doc, ["目标", "衡量方式"], [
        ["严格执行专注门槛", "focus < 70 时 allow=false，界面卡片不可用"],
        ["及时干预分心", "连续低专注 12 秒触发休息建议，优先于解锁"],
        ["识别设备异常", "未检测到人脸时锁定并提示正对屏幕"],
        ["控制学习强度", "超过 8 分钟且眨眼频繁时建议休息 60 秒"],
        ["正向激励", "结算时按正确率与平均专注给出 1.1/1.2 倍奖励"],
    ], widths=[6.0, 10.0], font_size=9)
    h2(doc, "16.2 环境—感知—决策—执行循环")
    para(doc,
         "环境是学习者与设备状态，感知层每 120 ms 从 FocusProvider 读取专注度、人脸存在性与眨眼率，"
         "会话层补充连续低专注时长、生命值、连击、正确率与待复习数量，组成 AgentContext；"
         "决策层按规则表逐条判断并仲裁；执行层由界面执行「解锁/变暗/休息弹窗/道具建议」，"
         "同时把决策写入 agent_log，形成可回看的闭环。")
    figure(doc, UML / "sequence_agent.png", "图 16-1 智能体感知—决策—执行顺序图", max_w=15.5)
    h2(doc, "16.3 知识表示与数据结构")
    table(doc, ["结构", "字段", "含义"], [
        ["AgentContext", "focus, prev_focus, low_focus_seconds, blink_rate, face_found, elapsed_seconds, lives, combo, wrong_in_row, answered, correct, avg_focus, due_reviews, phase", "一次决策所需的全部感知量"],
        ["AgentDecision", "rule, action, message, allow, priority, rest_seconds, score_multiplier, recommended_item, reason", "结构化决策与解释"],
        ["规则表", "R1 专注解锁、R2 休息干预、R3 人脸丢失、R4 疲劳检测、R5 结算奖励", "条件—动作映射"],
    ], widths=[3.0, 10.6, 2.4], font_size=8.4)
    para(doc,
         "决策仲裁采用优先级最大者胜出：R2（100）> R3（90）> R4（85）> R1（80）> R5（60）。"
         "例如专注度很高但已连续学习 10 分钟且眨眼频繁时，返回的建议是「休息」而不是「解锁」。"
         "推荐字段与主决策解耦，同一决策可同时携带「建议使用提示」或「准备复活」的信息。")
    h2(doc, "16.4 算法/模型选型与训练流程")
    para(doc,
         "选择规则型而不是机器学习，原因有三：第一，专注门槛、生命值、复习间隔都是课程要求中"
         "明确给出的业务规则，用规则表达最直接；第二，规则决策可解释，便于在界面上告诉用户"
         "「为什么卡片变暗」，也便于逐条编写单元测试；第三，无需训练数据与模型文件，"
         "部署体积小、启动快。")
    para(doc,
         "参数标定以设计要求与工程经验为主：解锁阈值 70 来自题目；警告线 55 用于区分「略有分心」"
         "与「明显分心」；连续低专注 12 秒、疲劳判定 8 分钟与 40 次/分眨眼率来自反复试用后的取值；"
         "复习间隔采用艾宾浩斯常用的 1/2/4/7/15/30 天。所有参数集中在 config.py，便于后续用真实"
         "学习数据做网格搜索或逻辑回归标定。")
    para(doc, "核心决策代码（节选）：")
    code_block(doc, """
def evaluate(self, ctx: AgentContext) -> AgentDecision:
    if ctx.phase == "result":
        return self._rule_reward(ctx)
    candidates = [self._rule_focus_gate(ctx)]
    if ctx.low_focus_seconds >= AGENT_LOW_SECONDS:
        candidates.append(self._rule_rest(ctx))
    if not ctx.face_found:
        candidates.append(self._rule_face_missing(ctx))
    if ctx.elapsed_seconds >= 480 and (ctx.blink_rate >= 40 or ctx.avg_focus < 65):
        candidates.append(self._rule_fatigue(ctx))
    decision = max(candidates, key=lambda d: d.priority)
    if ctx.wrong_in_row >= 2 and decision.recommended_item is None:
        decision.recommended_item = "hint"
    if ctx.due_reviews >= 15 and decision.action not in ("rest", "fatigue"):
        decision.message += f"｜另有 {ctx.due_reviews} 个词到期"
    return decision
""")
    h2(doc, "16.5 与面向对象系统的接口设计")
    para(doc,
         "智能体不持有界面与数据库引用，只接收不可变的 AgentContext，返回 AgentDecision，"
         "因此是纯函数式组件，可独立测试。GameSession 在 update_focus() 中组装上下文并调用，"
         "决定是否允许交互；界面只消费 decision.allow 与 message。决策日志由会话层负责落库，"
         "智能体本身不写数据库，保持职责单一。")
    figure(doc, UML / "sequence_game.png", "图 16-2 智能体与游戏会话的协作", max_w=14.0,
           max_h=21.0)
    h2(doc, "16.6 性能评估")
    table(doc, ["指标", "结果", "说明"], [
        ["单次决策耗时", "< 1 ms", "纯条件判断，无 I/O"],
        ["感知刷新周期", "120 ms", "满足设计要求 ≤1 s"],
        ["决策日志写入", "相同决策 8 秒最多 1 条", "避免每帧写库"],
        ["决策测试覆盖", "9 条用例全部通过", "见 11.3 节"],
        ["规则数量", "5 条主规则 + 3 条推荐规则", "满足 ≥3 分支要求"],
        ["聊天回复耗时", "< 1 ms", "本地词库匹配，无网络请求"],
    ], widths=[4.2, 6.0, 5.8], font_size=8.8)
    h2(doc, "16.7 伦理与风险")
    bullet(doc, "隐私：摄像头帧只存在于内存，不保存、不上传；数据库仅含学习记录，可一键重置。")
    bullet(doc, "误判风险：光照、眼镜、距离都会影响检测；提供模拟/脑电模式与可调阈值，避免把设备问题归咎于用户。")
    bullet(doc, "健康建议：休息与疲劳提示属于行为建议，不构成医学诊断；界面文案保持克制。")
    bullet(doc, "防作弊：专注度可被模拟模式绕过，仅适用于自主学习场景；若用于考核需接入可信设备与签名日志。")
    bullet(doc, "公平性：排行榜为离线样例，不用于真实排名；接入真实数据后需处理隐私授权与数据删除请求。")
    h2(doc, "16.8 单词陪练聊天智能体")
    para(doc,
         "单词陪练是本项目的第二个智能体，定位为「学习者的随身答疑与自测助手」，与专注教练互补："
         "专注教练在后台持续感知并主动干预，陪练则在用户主动发起对话时提供查词、出题、造句与学习建议。"
         "它完全离线运行，不调用任何云端接口，因此断网、无账号也能演示。")
    h3(doc, "16.8.1 架构与知识来源")
    para(doc,
         "ChatBot 是纯逻辑类（wordfocus/chatbot.py），不依赖 Tkinter，便于单独测试；ChatPage 只负责"
         "消息气泡渲染、输入框与滚动。ChatBot 的知识来源有两部分：一是当前 WordBank（音标、释义、"
         "所属词库、词频排名），二是只读的学习上下文（到期复习数、连续打卡、正确率、累计词数、下一关），"
         "由页面以回调形式注入，聊天过程不写数据库。")
    table(doc, ["意图", "触发示例", "处理方式"], [
        ["帮助", "帮助 / 能做什么 / ?", "返回功能清单与示例指令"],
        ["出题", "考我 / 出题 / 来一道", "从当前词库随机抽词，给出中文释义、首字母与长度，进入待答题状态"],
        ["查词", "abandon / abandon 什么意思", "返回音标、释义、所属词库与词频排名"],
        ["造句", "造句 abandon", "返回该词释义、音标与造句自查要点"],
        ["建议", "学习建议 / 进度", "结合到期数、连续打卡、正确率给出建议，并附「去复习/去闯关」按钮"],
        ["答题", "待答题状态下的任意输入", "判定对错；答对给出完整词条，答错继续提示首字母"],
        ["跳过", "跳过", "放弃当前题，回到普通对话"],
    ], widths=[2.6, 6.2, 7.2], font_size=8.6)
    h3(doc, "16.8.2 对话状态与回复结构")
    para(doc,
         "ChatBot 维护一个「当前题目」状态：进入出题后，用户的任何输入都优先按答案处理，直到答对或"
         "输入「跳过」，避免用户在中途说「你好」时被误判为答题。每次回复封装为 ChatReply，"
         "包含文本 text、可选动作 action（review/level）与按钮文案 action_label，"
         "页面据此决定是否显示快捷跳转，实现「对话—行动」的闭环。")
    code_block(doc, """
def reply(self, message: str) -> ChatReply:
    text = (message or "").strip()
    if not text:
        return ChatReply("说点什么吧，我来陪你练词。")
    if self._quiz is not None:          # 答题状态优先
        return self._answer_quiz(text)
    low = text.lower()
    if low in ("帮助", "help", "?", "？", "能做什么", "功能"):
        return ChatReply(HELP_TEXT)
    if any(w in low for w in _QUIZ_WORDS):
        return self._new_quiz()
    if any(w in low for w in _ADVICE_WORDS):
        return self._advice()
    if "造句" in text:
        return self._make_sentence(text)
    for token in _WORD_RE.findall(text):   # 查词
        found = self.bank.lookup(token.lower())
        if found is not None:
            return self._lookup_reply(found)
    return ChatReply("我没太理解。试试「考我」来一道题，或直接输入一个英文单词查意思。")
""")
    h3(doc, "16.8.3 与专注教练的差异")
    table(doc, ["维度", "专注教练 FocusCoachAgent", "单词陪练 ChatBot"], [
        ["触发方式", "系统每 120 ms 轮询自动决策", "用户输入文本后触发"],
        ["输入", "AgentContext（专注度、眨眼、生命、连击等）", "文本 + 当前词库 + 只读学习上下文"],
        ["输出", "AgentDecision（allow/action/priority/reason）", "ChatReply（文本 + 可选跳转）"],
        ["作用", "约束游戏规则、干预分心与疲劳", "答疑、自测、给学习建议"],
        ["状态", "以阈值与连续低专注时长为主", "以「是否处于待答题」为主"],
        ["实现位置", "wordfocus/focus/agent.py", "wordfocus/chatbot.py、ui/pages/chat.py"],
    ], widths=[2.6, 7.4, 6.0], font_size=8.6)
    h3(doc, "16.8.4 局限与扩展")
    bullet(doc, "意图识别基于关键词与正则，能稳定覆盖四类核心指令，但不擅长自由闲聊与多轮指代。")
    bullet(doc, "造句只提供自查要点，暂不自动批改句子；后续可接入语法检查或大模型评分。")
    bullet(doc, "ChatBot.reply() 是唯一对外接口，后续替换为大模型时只需保留离线词库兜底，页面无需改动。")
    para(doc,
         "验证方式见 11.6 节：查词、出题、答题、造句、建议、跳过与音频开关均逐项通过；"
         "聊天页的界面与交互截图见 8.3 节图 8-7。")


# --------------------------------------------------------------------------- 主函数
def main() -> None:
    doc = setup_document()
    cover(doc)
    abstract(doc)
    for chapter in (
        chapter_1, chapter_2, chapter_3, chapter_4, chapter_5, chapter_6,
        chapter_7, chapter_8, chapter_9, chapter_10, chapter_11, chapter_12,
        chapter_13, chapter_14, chapter_15, chapter_16,
    ):
        start = len(doc.paragraphs)
        chapter(doc)
        # 章标题另起一页：用「段前分页」而不是空段落分页，避免产生空白页
        for paragraph in doc.paragraphs[start:]:
            if paragraph.style.name == "Heading 1":
                paragraph.paragraph_format.page_break_before = True
                break
    output = DOCS / "软件工程设计报告.docx"
    doc.save(output)
    print("saved", output, output.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
