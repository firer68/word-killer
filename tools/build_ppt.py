"""生成答辩用团队汇报 PPT。

用法:
    python tools/build_ppt.py
输出:
    docs/第7组 基于专注度的单词记忆闯关游戏-团队汇报.pptx
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
SCREENS = ROOT / "docs" / "screens"
UML = ROOT / "docs" / "uml"
OUT = ROOT / "docs" / "第7组 基于专注度的单词记忆闯关游戏-团队汇报.pptx"

BG = RGBColor(0xF7, 0xF4, 0xEC)
INK = RGBColor(0x23, 0x30, 0x2B)
ACCENT = RGBColor(0x2E, 0x6B, 0x5E)
MUTED = RGBColor(0x6E, 0x7B, 0x74)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT = RGBColor(0xE3, 0xEA, 0xE4)

FONT = "微软雅黑"
W, H = Inches(13.333), Inches(7.5)


def blank(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG
    return slide


def textbox(slide, text, left, top, width, height, size=18, bold=False,
            color=INK, align=PP_ALIGN.LEFT, spacing=1.3):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = FONT
    return box


def rect(slide, left, top, width, height, color, shape=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape, left, top, width, height)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def header(slide, title, tag=""):
    rect(slide, Inches(0.9), Inches(0.75), Inches(0.12), Inches(0.62), ACCENT)
    textbox(slide, title, Inches(1.12), Inches(0.66), Inches(9.6), Inches(0.8),
            size=28, bold=True)
    if tag:
        textbox(slide, tag, Inches(10.4), Inches(0.78), Inches(2.2), Inches(0.5),
                size=12, color=MUTED, align=PP_ALIGN.RIGHT)
    rect(slide, Inches(0.9), Inches(1.62), Inches(11.5), Emu(9525), SOFT)


def bullets(slide, items, left, top, width, size=17, gap=0.62):
    y = top
    for i, item in enumerate(items):
        step = gap[i] if isinstance(gap, (list, tuple)) else gap
        rect(slide, left, y + Inches(0.11), Inches(0.1), Inches(0.1), ACCENT,
             shape=MSO_SHAPE.OVAL)
        textbox(slide, item, left + Inches(0.28), y, width, Inches(0.6), size=size)
        y += Inches(step)


def picture(slide, path, left, top, height):
    slide.shapes.add_picture(str(path), left, top, height=height)


def note(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------------- 各页
def slide_cover(prs):
    slide = blank(prs)
    rect(slide, 0, 0, Inches(0.34), H, ACCENT)
    textbox(slide, "软件工程 · 课程设计", Inches(1.2), Inches(1.35),
            Inches(8), Inches(0.5), size=18, color=MUTED)
    textbox(slide, "基于专注度的单词记忆闯关游戏", Inches(1.15), Inches(1.9),
            Inches(11), Inches(1.1), size=42, bold=True)
    textbox(slide, "第 7 组 ｜ 把「专注」做成通关条件", Inches(1.2), Inches(3.0),
            Inches(9), Inches(0.5), size=20, color=ACCENT, bold=True)
    rect(slide, Inches(1.2), Inches(3.72), Inches(5.4), Emu(12700), ACCENT)

    textbox(slide, "小组成员", Inches(1.2), Inches(4.0), Inches(3), Inches(0.4),
            size=14, color=MUTED)
    for i, (name, sid) in enumerate((("史泽生（组长）", "202500601007"),
                                     ("陈子豪", "202500601060"))):
        y = Inches(4.42) + Inches(0.46) * i
        textbox(slide, name, Inches(1.2), y, Inches(2.6), Inches(0.4), size=19)
        textbox(slide, sid, Inches(3.9), y, Inches(2.2), Inches(0.4), size=19)
    textbox(slide, "专业年级：物联网一班        指导教师：张金勇",
            Inches(1.2), Inches(5.55), Inches(9), Inches(0.5), size=15, color=MUTED)
    textbox(slide, "深圳技术大学", Inches(1.2), Inches(6.55), Inches(6), Inches(0.5),
            size=14, color=MUTED)
    note(slide, "开场：自我介绍与分工——我是组长史泽生，负责核心玩法与专注度检测；"
               "组员陈子豪负责陪练智能体与音效。汇报时长约 8 分钟。")
    return slide


def slide_background(prs):
    slide = blank(prs)
    header(slide, "选题背景与目标", "01 / 09")
    textbox(slide, "问题", Inches(0.95), Inches(1.95), Inches(5), Inches(0.5),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "背单词最依赖持续注意力，但软件只统计数量，不知道你是否在看",
        "「手指在点、眼睛在看手机」的无效学习无法被阻止",
        "专注度检测（摄像头 / 脑电）已足够便宜，却很少用于学习闭环",
    ], Inches(0.95), Inches(2.45), Inches(5.6), size=15, gap=[0.88, 0.72, 0])

    textbox(slide, "方案", Inches(7.0), Inches(1.95), Inches(5), Inches(0.5),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "摄像头实时估计人脸朝向与眨眼，输出 0~100 专注度",
        "专注度 ≥ 70 才能翻卡、作答；不达标卡片变暗并扣心",
        "生命值、连击、道具、星级、成就、复习组成完整游戏循环",
        "单机离线：双击即用、断网可用、进度存本地 SQLite",
    ], Inches(7.0), Inches(2.45), Inches(5.4), size=15, gap=[0.72, 0.72, 0.95, 0])

    rect(slide, Inches(0.95), Inches(6.35), Inches(11.4), Inches(0.62), SOFT)
    textbox(slide, "交付目标：可演示、可安装、可测试的 Windows 桌面游戏 + 完整课程设计文档",
            Inches(1.15), Inches(6.44), Inches(11), Inches(0.5), size=15, bold=True,
            color=ACCENT)
    note(slide, "强调选题动机：把注意力变成可度量、可反馈的通关资源，而不是单纯背单词工具。")


def slide_requirement(prs):
    slide = blank(prs)
    header(slide, "需求分析", "02 / 09")
    textbox(slide, "功能需求（10 项）", Inches(0.95), Inches(1.9), Inches(5.4), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    rows = [
        ("FR-01", "7 词库 × 50 关，按词频排序"),
        ("FR-02", "摄像头 / 脑电 / 模拟三种专注度源"),
        ("FR-03", "专注 ≥ 70 解锁，低于阈值扣心"),
        ("FR-04", "四选一闯关，连击与补考"),
        ("FR-05", "提示 / 跳过 / 复活道具"),
        ("FR-06", "艾宾浩斯 1·2·4·7·15·30 天复习"),
        ("FR-07", "专注教练智能体 + 离线陪练"),
        ("FR-08", "统计、成就、排行榜、CSV 导出"),
        ("FR-09", "开始 / 攻击 / 结束特效与音效"),
        ("FR-10", "目录版 exe + 可自选目录安装包"),
    ]
    for i, (code, text) in enumerate(rows):
        y = Inches(2.36) + Inches(0.42) * i
        textbox(slide, code, Inches(0.95), y, Inches(0.8), Inches(0.36), size=13,
                bold=True, color=ACCENT)
        textbox(slide, text, Inches(1.75), y, Inches(4.5), Inches(0.36), size=13)

    textbox(slide, "非功能需求", Inches(7.1), Inches(1.9), Inches(5), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "性能：640×480、约 20 fps，操作响应 < 100 ms",
        "可靠性：摄像头异常自动降级模拟模式，不崩溃",
        "兼容性：Win10/11；OpenCV 4.x（5.x 无 Haar）",
        "可维护：分层架构 + 19 个单元测试 + Git 分支提交",
        "可移植：支持中文路径，安装包免管理员权限",
    ], Inches(7.1), Inches(2.36), Inches(5.2), size=14, gap=[0.66, 0.66, 0.66, 0.66, 0])
    note(slide, "需求分析结论：功能 10 项、非功能 6 项，后面每一页都对应这里的编号。")


def slide_architecture(prs):
    slide = blank(prs)
    header(slide, "系统架构", "03 / 09")
    layers = [
        ("表现层", "ui/app 路由 · pages · theme · effects · audio", "440×880 手机竖屏，单窗口页面路由"),
        ("业务层", "game · scheduler · stats · achievements · agent", "闯关状态机、复习调度、统计、智能体决策"),
        ("领域层", "models · config", "领域模型与全局常量，不依赖 UI 与数据库"),
        ("数据层", "db · wordbank · words.json", "SQLite 9 张表，词库 11 380 词"),
        ("设备抽象层", "focus/base · camera · eeg · simulated", "统一 FocusProvider 接口，屏蔽设备差异"),
    ]
    for i, (name, modules, desc) in enumerate(layers):
        y = Inches(2.0) + Inches(0.86) * i
        rect(slide, Inches(1.0), y, Inches(1.9), Inches(0.72), ACCENT)
        textbox(slide, name, Inches(1.0), y + Inches(0.16), Inches(1.9), Inches(0.4),
                size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        rect(slide, Inches(2.95), y, Inches(6.4), Inches(0.72), SOFT)
        textbox(slide, modules, Inches(3.1), y + Inches(0.16), Inches(6.1), Inches(0.4),
                size=13)
        textbox(slide, desc, Inches(9.5), y + Inches(0.16), Inches(3.2), Inches(0.45),
                size=12, color=MUTED)

    textbox(slide, "一次交互：摄像头帧 → 专注度读数 → update_focus() → 智能体决策 → 卡片解锁/变暗 → 日志落库",
            Inches(1.0), Inches(6.55), Inches(11.4), Inches(0.5), size=13, color=ACCENT,
            bold=True)
    note(slide, "强调接口先行：FocusProvider 让三种数据源可互换，界面与业务代码不用改。")


def slide_focus(prs):
    slide = blank(prs)
    header(slide, "核心实现（一）：专注度检测", "04 / 09")
    textbox(slide, "算法流程", Inches(0.95), Inches(1.9), Inches(5), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "灰度 + 缩放 320×240，Haar 检测人脸与眼睛，取面积最大人脸",
        "专注度 = 100 − 惩罚（横向/纵向偏移、距离、抖动、眼睛不可见）",
        "眨眼：眼睛可见→不可见 0.08~0.7 s，近 60 s 频率判断疲劳",
        "指数平滑 α：下降 0.45 / 恢复 0.22，分心抓得快、恢复慢",
    ], Inches(0.95), Inches(2.4), Inches(5.6), size=13.5, gap=[0.62, 0.92, 0.62, 0])

    textbox(slide, "缺陷复盘：中文路径下模型加载失败", Inches(7.0), Inches(1.9),
            Inches(5.2), Inches(0.4), size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "现象：进入关卡即回退模拟模式，日志 Can't open file ... in read mode",
        "定位：CascadeClassifier 用窄字符路径，中文目录打不开 XML",
        "修复：模型复制到 %LOCALAPPDATA%\\FocusWord\\models 再加载",
        "兜底：assets 内置 XML 随包分发；OpenCV 锁定 4.10（5.x 已删 Haar）",
    ], Inches(7.0), Inches(2.4), Inches(5.3), size=13.5, gap=[0.92, 0.92, 0.66, 0])

    steps = [("① 复现", "同一模型分别放中/英文目录对比"),
             ("② 定位", "OpenCV 日志给出打不开文件的结论"),
             ("③ 修复", "复制到纯英文目录并做进程内缓存"),
             ("④ 回归", "重新打包 + 安装包静默安装验证")]
    for i, (title, desc) in enumerate(steps):
        x = Inches(0.95) + Inches(2.95) * i
        rect(slide, x, Inches(5.6), Inches(2.72), Inches(1.02), SOFT)
        textbox(slide, title, x + Inches(0.16), Inches(5.7), Inches(2.4), Inches(0.36),
                size=14, bold=True, color=ACCENT)
        textbox(slide, desc, x + Inches(0.16), Inches(6.08), Inches(2.45), Inches(0.5),
                size=11.5, color=MUTED)
    note(slide, "重点讲缺陷定位过程：同一模型文件分别放中英文目录对比，OpenCV 日志直接给出结论。")


def slide_game(prs):
    slide = blank(prs)
    header(slide, "核心实现（二）：闯关、复习与智能体", "05 / 09")
    textbox(slide, "闯关状态机", Inches(0.95), Inches(1.88), Inches(3.6), Inches(0.4),
            size=15, bold=True, color=ACCENT)
    bullets(slide, [
        "memorize → quiz → result，生命归零转 failed",
        "得分 = 100 + 连击×10 + 专注加成；答错扣心并补考（≤2 次）",
        "三星按正确率 ≥90% / ≥75% / ≥50%，金币叠加高专注奖励",
    ], Inches(0.95), Inches(2.32), Inches(3.5), size=12.5, gap=[0.92, 0.92, 0])

    textbox(slide, "复习调度", Inches(4.75), Inches(1.88), Inches(3.4), Inches(0.4),
            size=15, bold=True, color=ACCENT)
    bullets(slide, [
        "艾宾浩斯 1·2·4·7·15·30 天间隔",
        "答错重置为次日到期",
        "启动后每 60 s 轮询并提醒",
    ], Inches(4.75), Inches(2.32), Inches(3.5), size=12.5, gap=[0.62, 0.62, 0])

    textbox(slide, "离线陪练智能体", Inches(8.55), Inches(1.88), Inches(3.9), Inches(0.4),
            size=15, bold=True, color=ACCENT)
    bullets(slide, [
        "意图识别：打招呼 / 出题 / 讲解 / 建议",
        "「考考我」从当前词库抽词出四选一",
        "回复引用词库与专注度，断网可演示",
    ], Inches(8.55), Inches(2.32), Inches(3.9), size=12.5, gap=[0.92, 0.62, 0])

    textbox(slide, "专注教练智能体：5 条规则，按优先级仲裁，决策可解释",
            Inches(0.95), Inches(4.35), Inches(8), Inches(0.4), size=15, bold=True,
            color=ACCENT)
    rows = [
        ("优先级", "规则", "触发条件", "决策"),
        ("100", "R2-休息干预", "连续 12 s 专注 < 55", "建议 20 s 深呼吸"),
        ("90", "R3-人脸丢失", "摄像头未检测到人脸", "提示正对屏幕"),
        ("85", "R4-疲劳检测", "≥8 min 且眨眼 ≥40 或平均专注 <65", "建议休息 60 s"),
        ("80", "R1-专注解锁", "专注 ≥70 / 55~69 / <55", "解锁 / 警告 / 锁定"),
        ("60", "R5-结算奖励", "平均专注 ≥ 85", "分数 ×1.1~1.2"),
    ]
    shape = slide.shapes.add_table(len(rows), 4, Inches(0.95), Inches(4.82),
                                   Inches(11.4), Inches(2.32))
    table = shape.table
    for i, width in enumerate([Inches(1.3), Inches(2.7), Inches(4.5), Inches(2.9)]):
        table.columns[i].width = width
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = value
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = ACCENT
            else:
                cell.fill.fore_color.rgb = WHITE if r % 2 == 1 else SOFT
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if c != 2 else PP_ALIGN.LEFT
                for run in p.runs:
                    run.font.size = Pt(11.5)
                    run.font.name = FONT
                    run.font.bold = r == 0
                    run.font.color.rgb = WHITE if r == 0 else INK
    note(slide, "智能体强调可解释：每条决策都有触发条件、动作与理由，并写入 agent_log 表。")


def slide_effect(prs):
    slide = blank(prs)
    header(slide, "运行效果", "06 / 09")
    items = [
        (SCREENS / "01_home.png", "首页"),
        (SCREENS / "02_levels.png", "关卡地图"),
        (SCREENS / "03_intro.png", "开始特效"),
        (SCREENS / "05_game_quiz.png", "专注解锁答题"),
        (SCREENS / "06b_battle.png", "答对攻击特效"),
        (SCREENS / "07_game_result.png", "结算与星级"),
    ]
    x = Inches(0.85)
    for path, text in items:
        picture(slide, path, x, Inches(1.95), Inches(3.9))
        textbox(slide, text, x, Inches(6.02), Inches(1.9), Inches(0.4), size=12,
                color=MUTED, align=PP_ALIGN.CENTER)
        x += Inches(2.02)
    textbox(slide, "专注度实时显示；低于 70 卡片变暗锁定；答对后人物 1 向人物 2 发射火焰（t² 加速）",
            Inches(0.95), Inches(6.55), Inches(11.4), Inches(0.5), size=13.5,
            color=ACCENT, bold=True)
    note(slide, "演示时按此顺序：首页 → 关卡 → 开始特效 → 答题 → 攻击 → 结算。")


def slide_delivery(prs):
    slide = blank(prs)
    header(slide, "测试与交付", "07 / 09")
    textbox(slide, "测试", Inches(0.95), Inches(1.9), Inches(3), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "19 个 unittest 用例全部通过（词库 5 / 复习 4 / 智能体 5 / 闯关 5）",
        "tools/smoke_ui.py 遍历 13 个页面并截图",
        "安装包静默安装 → 启动 → 卸载全流程验证",
    ], Inches(0.95), Inches(2.4), Inches(5.5), size=14, gap=0.9)

    textbox(slide, "交付物", Inches(7.0), Inches(1.9), Inches(4), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "目录版：dist\\FocusWord（exe + _internal，约 179 MB）",
        "安装包：FocusWord_Setup_1.0.0.exe（51.6 MB，可自选目录）",
        "文档：课程设计报告（docx + PDF）、UML 图",
        "演示：3 分钟录屏视频（1920×1080）",
    ], Inches(7.0), Inches(2.4), Inches(5.4), size=14, gap=0.9)

    picture(slide, SCREENS / "11_settings.png", Inches(1.3), Inches(4.95), Inches(2.05))
    textbox(slide, "设置页：摄像头 / 脑电 / 模拟模式切换", Inches(1.3), Inches(7.05),
            Inches(5), Inches(0.3), size=11, color=MUTED)
    note(slide, "交付强调可安装与可回归：改一行代码都有测试兜底，安装包装完即用。")


def slide_team(prs):
    slide = blank(prs)
    header(slide, "小组分工与任务量", "08 / 09")
    table_shape = slide.shapes.add_table(4, 4, Inches(0.95), Inches(2.0),
                                         Inches(11.4), Inches(3.3))
    table = table_shape.table
    widths = [Inches(2.2), Inches(2.6), Inches(5.2), Inches(1.4)]
    for i, width in enumerate(widths):
        table.columns[i].width = width
    heads = ["成员", "学号 / 角色", "主要工作", "任务量"]
    data = [
        ["史泽生", "202500601007\n组长（队长）",
         "总体架构与数据库；词库与分关；专注度检测；闯关与道具；复习、统计、成就；界面与特效；测试、打包、报告与视频", "65%"],
        ["陈子豪", "202500601060\n组员",
         "离线陪练聊天智能体；音效与 BGM 素材处理与播放封装；界面素材适配与联调测试", "35%"],
        ["合计", "2 人", "组长统筹核心玩法与设备侧，组员负责智能体与音频侧", "100%"],
    ]
    for c, head in enumerate(heads):
        cell = table.cell(0, c)
        cell.text = head
        cell.fill.solid()
        cell.fill.fore_color.rgb = ACCENT
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for run in p.runs:
                run.font.size = Pt(14)
                run.font.bold = True
                run.font.color.rgb = WHITE
                run.font.name = FONT
    for r, row in enumerate(data, start=1):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = value
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r % 2 == 1 else SOFT
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if c != 2 else PP_ALIGN.LEFT
                for run in p.runs:
                    run.font.size = Pt(12)
                    run.font.name = FONT
                    run.font.color.rgb = INK

    textbox(slide, "协作方式：接口先行（models.py / config.py 约定）· GitHub 分支提交 · 合并前必须跑通单元测试",
            Inches(0.95), Inches(5.75), Inches(11.4), Inches(0.5), size=14,
            color=ACCENT, bold=True)
    note(slide, "分工页要讲清百分比依据：按模块与投入工时折算，组长兼总体设计与集成。")


def slide_summary(prs):
    slide = blank(prs)
    header(slide, "总结与展望", "09 / 09")
    textbox(slide, "已完成", Inches(0.95), Inches(1.95), Inches(5), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "7 词库 350 关 + 三种专注度数据源",
        "闯关、道具、星级、成就、排行榜完整闭环",
        "可解释专注教练 + 离线陪练智能体",
        "19 个单元测试通过，安装包已验证",
        "报告、UML、演示视频齐全",
    ], Inches(0.95), Inches(2.45), Inches(5.5), size=14, gap=0.78)

    textbox(slide, "可改进", Inches(7.0), Inches(1.95), Inches(5), Inches(0.4),
            size=16, bold=True, color=ACCENT)
    bullets(slide, [
        "专注度改用轻量关键点模型，提升戴眼镜/弱光准确率",
        "陪练智能体引入本地小模型，提升回复多样性",
        "排行榜接入真实服务端，支持班级对抗",
        "补充例句发音与跟读评测",
    ], Inches(7.0), Inches(2.45), Inches(5.4), size=14, gap=0.78)

    rect(slide, Inches(0.95), Inches(6.2), Inches(11.4), Inches(0.9), SOFT)
    textbox(slide, "谢谢老师，请批评指正！", Inches(0.95), Inches(6.42),
            Inches(11.4), Inches(0.5), size=20, bold=True, color=ACCENT,
            align=PP_ALIGN.CENTER)
    note(slide, "结束语：一句话总结——把注意力变成通关资源；欢迎提问。")


def main() -> None:
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    slide_cover(prs)
    slide_background(prs)
    slide_requirement(prs)
    slide_architecture(prs)
    slide_focus(prs)
    slide_game(prs)
    slide_effect(prs)
    slide_delivery(prs)
    slide_team(prs)
    slide_summary(prs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"已生成: {OUT}（{len(prs.slides)} 页）")


if __name__ == "__main__":
    main()
