"""闯关界面：专注度面板、翻卡记忆、四选一测试与结算。"""

from __future__ import annotations

import tkinter as tk
from typing import Optional

from PIL import Image, ImageTk

from ...config import BANKS, ITEMS
from ...focus.base import FocusProvider
from ...game import GameSession
from ...models import AnswerOutcome, FocusReading
from .. import theme
from ..base import BasePage
from ..effects import EffectPlayer
from ..theme import ACCENT, BG, DANGER, DIM, GOLD, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import CanvasButton, Hearts, ProgressBar

WORD_CARD_W = 368
WORD_CARD_H = 228


class GamePage(BasePage):
    def build(self) -> None:
        self.bank = self.options.get("bank") or self.app.user.current_bank
        self.level_no = int(self.options.get("level_no", 0))
        self.kind = self.options.get("kind", "level")
        self._destroyed = False
        self._feedback: Optional[AnswerOutcome] = None
        self._animating = False
        self._allow = False
        self._rest_frame: Optional[tk.Frame] = None
        self._rest_offered = False
        self._photo = None
        self._option_buttons: list[CanvasButton] = []
        self._after_id: Optional[str] = None

        if self.kind == "level":
            size = self.app.user.level_word_count
            words = self.app.bank.level(self.bank, self.level_no, size).words
            title = f"{BANKS[self.bank]['name']} · 第 {self.level_no} 关"
        else:
            words = list(self.options.get("words", []))
            title = "复习巩固"
        if not words:
            self.header("无法开始", "词量不足，请返回调整设置", back="levels")
            return

        self.provider, fallback = self.app.create_focus_provider(self.app.user.focus_mode)
        self.session = GameSession(
            db=self.app.db,
            user=self.app.user,
            bank=self.bank,
            level_no=self.level_no,
            words=words,
            wordbank=self.app.bank,
            kind=self.kind,
            scheduler=self.app.scheduler,
            agent=self.app.agent,
            achievements=self.app.achievements,
        )
        self._build_layout(title)
        self._render_stage()
        self.fx = EffectPlayer(self.app)
        if self.kind == "level":
            self.after(120, self.fx.intro)
        if fallback:
            self.after(400, lambda: self.app.toast(f"{fallback}，已切换为模拟模式", 3200))
        self._poll_focus()

    # ------------------------------------------------------------------ 布局
    def _build_layout(self, title: str) -> None:
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=16, pady=(10, 0))
        back = tk.Label(bar, text="‹", bg=BG, fg=INK, font=theme.font(26),
                        cursor="hand2")
        back.pack(side="left", padx=(0, 4))
        back.bind("<Button-1>", lambda _e: self._exit())
        box = tk.Frame(bar, bg=BG)
        box.pack(side="left")
        tk.Label(box, text=title, bg=BG, fg=INK,
                 font=theme.font(15, "bold")).pack(anchor="w")
        self.progress_label = tk.Label(box, text="", bg=BG, fg=MUTED,
                                       font=theme.font(9))
        self.progress_label.pack(anchor="w")
        self.hearts = Hearts(bar, total=3, bg=BG)
        self.hearts.pack(side="right")

        item_bar = tk.Frame(self, bg=BG)
        item_bar.pack(fill="x", padx=20, pady=(6, 0))
        self.hint_btn = CanvasButton(item_bar, "提示 0", self._use_hint, width=88,
                                     height=30, radius=9, font_size=9, bg=BG,
                                     fill=SOFT, fg=ACCENT)
        self.hint_btn.pack(side="left")
        self.skip_btn = CanvasButton(item_bar, "跳过 0", self._use_skip, width=88,
                                     height=30, radius=9, font_size=9, bg=BG,
                                     fill="#F1EEE6", fg=INK)
        self.skip_btn.pack(side="left", padx=6)
        tk.Label(item_bar, text="专注度不足时点击卡片会扣一颗心", bg=BG, fg=MUTED,
                 font=theme.font(8)).pack(side="right")

        # ------------------------------------------------------------ 专注度面板
        panel = tk.Frame(self, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        panel.pack(fill="x", padx=20, pady=(8, 6))
        left = tk.Frame(panel, bg=PAPER)
        left.pack(side="left", padx=10, pady=8)
        self.preview = tk.Canvas(left, width=156, height=117, bg="#EFECE4",
                                 highlightthickness=0, bd=0)
        self.preview.pack()
        if self.provider.mode == "simulated":
            self.manual_scale = tk.Scale(
                left, from_=0, to=100, orient="horizontal", length=150,
                bg=PAPER, fg=MUTED, troughcolor="#E4E0D6", highlightthickness=0,
                bd=0, sliderlength=14, font=theme.font(7), showvalue=False,
                command=lambda v: self.provider.set_manual(int(float(v))),
            )
            self.manual_scale.set(78)
            self.manual_scale.pack(pady=(2, 0))
        else:
            self.manual_scale = None

        right = tk.Frame(panel, bg=PAPER)
        right.pack(side="left", fill="both", expand=True, padx=(4, 12), pady=8)
        score_row = tk.Frame(right, bg=PAPER)
        score_row.pack(fill="x")
        self.score_label = tk.Label(score_row, text="--", bg=PAPER, fg=INK,
                                    font=theme.font(26, "bold"))
        self.score_label.pack(side="left")
        tk.Label(score_row, text="/100 专注度", bg=PAPER, fg=MUTED,
                 font=theme.font(8)).pack(side="left", pady=(10, 0), padx=2)
        self.mode_label = tk.Label(score_row, text=self.provider.title, bg=PAPER,
                                   fg=MUTED, font=theme.font(8))
        self.mode_label.pack(side="right", pady=(10, 0))
        self.status_label = tk.Label(right, text="等待数据", bg=PAPER, fg=MUTED,
                                     font=theme.font(9), anchor="w")
        self.status_label.pack(fill="x")
        self.focus_bar = ProgressBar(right, width=196, height=6, bg=PAPER)
        self.focus_bar.pack(anchor="w", pady=(4, 6))
        self.agent_label = tk.Label(right, text="智能体：等待专注度数据", bg=PAPER,
                                    fg=MUTED, font=theme.font(8), wraplength=200,
                                    justify="left", anchor="w")
        self.agent_label.pack(fill="x")

        self.stage = tk.Frame(self, bg=BG)
        self.stage.pack(fill="both", expand=True, padx=20, pady=(4, 12))

    # ------------------------------------------------------------------ 专注度轮询
    def _poll_focus(self) -> None:
        if self._destroyed or not self.winfo_exists():
            return
        reading = self.provider.read()
        decision = self.session.update_focus(reading)
        self._update_focus_panel(reading, decision)
        if decision.allow != self._allow:
            self._allow = decision.allow
            self._apply_gate()
        if decision.action == "rest" and not self._rest_offered:
            self._rest_offered = True
            self._show_rest(decision.rest_seconds or 20, decision.message)
        if self._allow and reading.score >= self.app.user.focus_threshold + 5:
            self._rest_offered = False
        self._after_id = self.after(120, self._poll_focus)

    def _update_focus_panel(self, reading: FocusReading, decision) -> None:
        self.score_label.configure(text=str(reading.score))
        color = ACCENT if reading.score >= self.app.user.focus_threshold else DANGER
        self.score_label.configure(fg=color)
        status = reading.status or ""
        if reading.source.startswith("eeg") and reading.bands:
            bands = reading.bands
            status += f"  α{bands.get('alpha', 0):.0f} β{bands.get('beta', 0):.0f} " \
                      f"θ{bands.get('theta', 0):.0f}"
        self.status_label.configure(text=status, fg=color if reading.face_found else MUTED)
        self.focus_bar.set(reading.score / 100)
        self.focus_bar.set_color(color)
        text = f"{decision.rule}：{decision.message}"
        self.agent_label.configure(text=text,
                                   fg=INK if decision.allow else DANGER)
        self.progress_label.configure(text=self.session.progress_text)
        self._draw_preview(reading)

    def _draw_preview(self, reading: FocusReading) -> None:
        if self.provider.mode == "camera" and reading.frame is not None:
            image = Image.fromarray(reading.frame).resize((156, 117))
            self._photo = ImageTk.PhotoImage(image)
            self.preview.delete("all")
            self.preview.create_image(0, 0, anchor="nw", image=self._photo)
            return
        self.preview.delete("all")
        if self.provider.mode == "eeg":
            bands = reading.bands or {}
            self.preview.create_text(78, 16, text="脑电频段功率", fill=MUTED,
                                     font=theme.font(9, "bold"))
            for idx, key in enumerate(("alpha", "beta", "theta")):
                value = min(30.0, float(bands.get(key, 0)))
                y = 38 + idx * 24
                self.preview.create_text(12, y, text=key.upper(), anchor="w",
                                         fill=MUTED, font=theme.font(8))
                self.preview.create_rectangle(42, y - 6, 42 + value * 3.4, y + 4,
                                              fill=ACCENT, outline=ACCENT)
                self.preview.create_text(146, y, text=f"{value:.0f}", anchor="e",
                                         fill=MUTED, font=theme.font(8))
        else:
            self.preview.create_text(78, 34, text="模拟信号", fill=MUTED,
                                     font=theme.font(10, "bold"))
            self.preview.create_text(78, 62, text=f"{reading.score}", fill=INK,
                                     font=theme.font(26, "bold"))
            self.preview.create_text(78, 94, text="拖动下方滑杆调整专注度", fill=MUTED,
                                     font=theme.font(8))

    # ------------------------------------------------------------------ 阶段渲染
    def _render_stage(self) -> None:
        for child in self.stage.winfo_children():
            child.destroy()
        self._option_buttons = []
        phase = self.session.phase
        if phase == "memorize":
            self._render_memorize()
        elif phase == "quiz":
            self._render_quiz()
        elif phase == "failed":
            self._render_failed()
        else:
            self._render_result()
        self.hearts.set_lives(self.session.lives)
        self._update_items()

    def _render_memorize(self) -> None:
        word = self.session.memorize_word
        if word is None:
            return
        tk.Label(self.stage, text="第一步 · 保持专注并翻开卡片", bg=BG, fg=MUTED,
                 font=theme.font(9)).pack(pady=(6, 4))
        self.card_canvas = tk.Canvas(self.stage, width=WORD_CARD_W, height=WORD_CARD_H,
                                     bg=BG, highlightthickness=0, bd=0, cursor="hand2")
        self.card_canvas.pack()
        self.card_canvas.bind("<Button-1>", lambda _e: self._flip_card())
        self._draw_card(1.0)

        self.memo_hint = tk.Label(self.stage, text="", bg=BG, fg=MUTED,
                                  font=theme.font(9), wraplength=340, justify="center")
        self.memo_hint.pack(pady=(10, 6))
        self.next_btn = CanvasButton(self.stage, "下一个", self._next_memorize,
                                     width=368, height=44, bg=BG)
        if self.session.memorize_revealed:
            self.next_btn.pack()
        else:
            self.next_btn.pack_forget()
        self._refresh_card_state()

    def _draw_card(self, scale: float = 1.0) -> None:
        if not hasattr(self, "card_canvas") or not self.card_canvas.winfo_exists():
            return
        canvas = self.card_canvas
        canvas.delete("all")
        width = WORD_CARD_W * max(scale, 0.03)
        x0 = (WORD_CARD_W - width) / 2
        fill = PAPER if self._allow else DIM
        outline = ACCENT if self._allow else LINE
        theme.round_rect(canvas, x0, 2, x0 + width, WORD_CARD_H - 2, 18,
                         fill=fill, outline=outline)
        if scale < 0.2:
            return
        word = self.session.memorize_word
        if word is None:
            return
        center = WORD_CARD_W / 2
        if self.session.memorize_revealed:
            canvas.create_text(center, 70, text=word.word, fill=INK,
                               font=(theme.FONT_EN, 30, "bold"))
            if word.phonetic:
                canvas.create_text(center, 108, text=f"/{word.phonetic}/", fill=MUTED,
                                   font=(theme.FONT_EN, 11))
            canvas.create_line(70, 132, WORD_CARD_W - 70, 132, fill=LINE)
            canvas.create_text(center, 172, text=word.meaning, fill=INK,
                               font=theme.font(13), width=310, justify="center")
        else:
            canvas.create_text(center, 92, text=word.word, fill=INK,
                               font=(theme.FONT_EN, 34, "bold"))
            if word.phonetic:
                canvas.create_text(center, 132, text=f"/{word.phonetic}/", fill=MUTED,
                                   font=(theme.FONT_EN, 11))
            hint = ("点击翻开" if self._allow else
                    f"专注度需 ≥ {self.app.user.focus_threshold}，卡片暂时变暗")
            canvas.create_text(center, 196, text=hint,
                               fill=ACCENT if self._allow else MUTED,
                               font=theme.font(9))

    def _refresh_card_state(self) -> None:
        if self.session.phase != "memorize" or self.session.memorize_revealed:
            return
        if not hasattr(self, "card_canvas"):
            return
        self._draw_card(1.0)
        text = ("专注达标，可以翻卡" if self._allow
                else "先调整状态：坐正、注视屏幕、保持眨眼自然")
        self.memo_hint.configure(text=text,
                                 fg=ACCENT if self._allow else DANGER)

    def _flip_card(self) -> None:
        if self._animating or self.session.memorize_revealed:
            return
        if not self._allow:
            self._penalize()
            return
        self._animating = True
        for idx, scale in enumerate((1.0, 0.72, 0.4, 0.12)):
            self.after(idx * 40, lambda s=scale: self._draw_card(s))
        self.after(170, self._reveal_mid)
        for idx, scale in enumerate((0.12, 0.4, 0.72, 1.0)):
            self.after(210 + idx * 40, lambda s=scale: self._draw_card(s))
        self.after(390, self._flip_done)

    def _reveal_mid(self) -> None:
        self.session.reveal_memorize()

    def _flip_done(self) -> None:
        self._animating = False
        if not self._destroyed:
            self._render_stage()

    def _next_memorize(self) -> None:
        self.session.advance_memorize()
        self._feedback = None
        self._render_stage()

    def _render_quiz(self) -> None:
        for child in self.stage.winfo_children():
            child.destroy()
        self._option_buttons = []
        question = self.session.question
        if question is None:
            return
        word = question.word
        head = tk.Frame(self.stage, bg=BG)
        head.pack(fill="x", pady=(2, 2))
        tk.Label(head, text=word.word, bg=BG, fg=INK,
                 font=(theme.FONT_EN, 26, "bold")).pack(anchor="w")
        if word.phonetic:
            tk.Label(head, text=f"/{word.phonetic}/", bg=BG, fg=MUTED,
                     font=(theme.FONT_EN, 10)).pack(anchor="w")
        tk.Label(head, text="选出正确的中文释义", bg=BG, fg=MUTED,
                 font=theme.font(9)).pack(anchor="w", pady=(2, 0))

        feedback = self._feedback
        for idx, option in enumerate(question.options):
            masked = idx in question.masked
            if feedback is not None:
                if idx == question.correct_index:
                    fill, fg, outline = SOFT, ACCENT, ACCENT
                elif idx == question.options.index(feedback.chosen) and not feedback.correct:
                    fill, fg, outline = "#F6E8E4", DANGER, DANGER
                else:
                    fill, fg, outline = PAPER, MUTED, LINE
                command = None
            elif masked:
                fill, fg, outline = "#F1EEE6", "#B0ABA0", "#F1EEE6"
                command = None
            else:
                fill, fg, outline = PAPER, INK, LINE
                command = lambda i=idx: self._choose(i)
            text = f"{chr(65 + idx)}. {option}" if not masked else f"{chr(65 + idx)}. 已排除"
            if not masked:
                text = f"{chr(65 + idx)}. {self._short_meaning(option)}"
            button = CanvasButton(self.stage, text, command, width=398, height=54,
                                  radius=12, font_size=10, bold=False, bg=BG,
                                  fill=fill, fg=fg, outline=outline, wrap=330)
            button.pack(pady=3)
            if feedback is None:
                button.set_enabled(self._allow and not masked)
            if masked:
                button.set_text(f"{chr(65 + idx)}. 已排除")
            self._option_buttons.append(button)

        if feedback is not None:
            color = ACCENT if feedback.correct else DANGER
            text = ("回答正确" if feedback.correct
                    else f"答错了，正确释义：{feedback.expected}")
            if feedback.requeued:
                text += "（这个词稍后会再出现）"
            tk.Label(self.stage, text=text, bg=BG, fg=color, font=theme.font(10, "bold"),
                     wraplength=380, justify="left").pack(anchor="w", pady=(8, 2))
            CanvasButton(self.stage, "继续", self._continue,
                         width=398, height=44, bg=BG).pack(pady=(4, 0))
        else:
            tk.Label(self.stage, text=f"提示：专注度 ≥ {self.app.user.focus_threshold} "
                                      "才能选择，低于门槛点击会扣心",
                     bg=BG, fg=MUTED, font=theme.font(8),
                     wraplength=380, justify="left").pack(anchor="w", pady=(8, 0))

    def _short_meaning(self, text: str, limit: int = 30) -> str:
        """选项只显示释义主干，完整释义在答错反馈中展示。"""
        body = text.strip()
        for sep in ("；", ";", "，"):
            if sep in body:
                head = body.split(sep)[0]
                if len(head) >= 14:
                    body = head
                    break
        if len(body) > limit:
            body = body[:limit].rstrip("，,;； ") + "…"
        return body

    def _choose(self, index: int) -> None:
        if self._feedback is not None or self._animating:
            return
        if not self._allow:
            self._penalize()
            return
        outcome = self.session.answer(index)
        if outcome is None:
            return
        if outcome.correct:
            self.fx.battle()
        self._feedback = outcome
        self.hearts.set_lives(self.session.lives)
        if self.session.phase == "failed":
            self.after(700, self._render_stage)
        else:
            self._render_quiz()
    def _continue(self) -> None:
        self._feedback = None
        self.session.advance_question()
        self._render_stage()

    def _use_hint(self) -> None:
        if self.session.phase != "quiz" or self._feedback is not None:
            return
        if self.session.item_count("hint") <= 0:
            self.app.toast("提示道具已用完，可在「我的」用金币购买")
            return
        masked = self.session.use_hint()
        if masked:
            self._render_quiz()
            self._update_items()

    def _use_skip(self) -> None:
        if self.session.phase != "quiz" or self._feedback is not None:
            return
        if self.session.item_count("skip") <= 0:
            self.app.toast("跳过道具已用完，可在「我的」用金币购买")
            return
        if self.session.use_skip():
            self._feedback = None
            self._render_stage()

    def _update_items(self) -> None:
        if hasattr(self, "hint_btn"):
            self.hint_btn.set_text(f"提示 {self.session.item_count('hint')}")
            self.skip_btn.set_text(f"跳过 {self.session.item_count('skip')}")
            usable = self.session.phase == "quiz" and self._feedback is None
            self.hint_btn.set_enabled(usable)
            self.skip_btn.set_enabled(usable)

    def _apply_gate(self) -> None:
        if self.session.phase == "memorize":
            self._refresh_card_state()
        elif self.session.phase == "quiz" and self._feedback is None:
            for idx, button in enumerate(self._option_buttons):
                masked = (self.session.question is not None
                          and idx in self.session.question.masked)
                button.set_enabled(self._allow and not masked)
        if self._allow:
            self._rest_offered = False

    def _penalize(self) -> None:
        if self.session.try_distraction_penalty():
            self.hearts.set_lives(self.session.lives)
            self.app.toast("专注度不足，扣除一颗心", 1600)
            if self.session.phase == "failed":
                self._render_stage()

    # ------------------------------------------------------------------ 结算
    def _render_failed(self) -> None:
        box = tk.Frame(self.stage, bg=BG)
        box.pack(fill="both", expand=True)
        tk.Label(box, text="♥ ♥ ♥", bg=BG, fg="#D7D3C8",
                 font=theme.font(16)).pack(pady=(10, 4))
        tk.Label(box, text="生命值耗尽", bg=BG, fg=INK,
                 font=theme.font(18, "bold")).pack()
        tk.Label(box, text=f"本次已答 {self.session.answered} 题，正确 {self.session.correct} 题",
                 bg=BG, fg=MUTED, font=theme.font(10)).pack(pady=(4, 14))
        if self.session.item_count("revive") > 0:
            CanvasButton(box, f"使用复活道具（剩余 {self.session.item_count('revive')}）",
                         self._revive, width=368, height=44).pack(pady=4)
        CanvasButton(box, "重新挑战", self._restart, width=368, height=44,
                     fill=SOFT, fg=ACCENT).pack(pady=4)
        CanvasButton(box, "返回", self._exit, width=368, height=44,
                     fill="#EFECE4", fg=INK).pack(pady=4)
        tk.Label(box, text="复活后可继续当前关卡，每关限一次",
                 bg=BG, fg=MUTED, font=theme.font(8)).pack(pady=(8, 0))
        self.after(240, self._play_outro)

    def _revive(self) -> None:
        if self.session.use_revive():
            self.fx.cancel()
            self._feedback = None
            self._render_stage()
            self.app.toast("已复活，继续加油")
        else:
            self.app.toast("无法复活：道具不足或本关已使用过")

    def _render_result(self) -> None:
        result = self.session.finish()
        if result is None:
            return
        self.app.refresh_user()
        stars = "★" * result.stars + "☆" * (3 - result.stars)
        wrap = tk.Frame(self.stage, bg=BG)
        wrap.pack(fill="both", expand=True)
        title = "闯关成功" if self.kind == "level" else "复习完成"
        tk.Label(wrap, text=title, bg=BG, fg=INK,
                 font=theme.font(19, "bold")).pack(pady=(8, 0))
        tk.Label(wrap, text=stars, bg=BG, fg=GOLD if result.stars else MUTED,
                 font=theme.font(24)).pack()
        tk.Label(wrap, text=f"得分 {result.score} · 金币 +{result.coins}",
                 bg=BG, fg=INK, font=theme.font(12, "bold")).pack(pady=(2, 6))

        grid = tk.Frame(wrap, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        grid.pack(fill="x", pady=4)
        items = [
            ("正确率", f"{result.correct}/{result.answered}"),
            ("平均专注", f"{result.avg_focus:.0f}"),
            ("最高连击", str(result.max_combo)),
            ("用时", f"{result.minutes} 分钟"),
        ]
        for idx, (label, value) in enumerate(items):
            cell = tk.Frame(grid, bg=PAPER)
            cell.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=12, pady=8)
            tk.Label(cell, text=label, bg=PAPER, fg=MUTED,
                     font=theme.font(9)).pack(anchor="w")
            tk.Label(cell, text=value, bg=PAPER, fg=INK,
                     font=theme.font(13, "bold")).pack(anchor="w")
        for col in range(2):
            grid.columnconfigure(col, weight=1)

        if result.new_achievements:
            tk.Label(wrap, text="新成就：" + "、".join(a.title for a in result.new_achievements),
                     bg=BG, fg=GOLD, font=theme.font(10, "bold"),
                     wraplength=380).pack(pady=(6, 0))
        note = self._settlement_note(result)
        tk.Label(wrap, text=note, bg=BG, fg=MUTED, font=theme.font(8),
                 wraplength=380, justify="left").pack(pady=(6, 8))

        if self.kind == "level" and result.stars > 0 and self.level_no < 50:
            CanvasButton(wrap, f"进入第 {self.level_no + 1} 关",
                         lambda: self.app.show("game", bank=self.bank,
                                               level_no=self.level_no + 1,
                                               kind="level"),
                         width=368, height=44).pack(pady=3)
        CanvasButton(wrap, "再练一次", self._restart, width=368, height=42,
                     fill=SOFT, fg=ACCENT).pack(pady=3)
        CanvasButton(wrap, "返回关卡地图" if self.kind == "level" else "返回首页",
                     lambda: self.app.show("levels" if self.kind == "level" else "home"),
                     width=368, height=42, fill="#EFECE4", fg=INK).pack(pady=3)
        self.after(240, self._play_outro)

    def _play_outro(self) -> None:
        if not self._destroyed:
            self.fx.outro()

    def _settlement_note(self, result) -> str:
        if result.avg_focus >= 85:
            return "智能体 R5：全程平均专注 ≥ 85，已获得专注加成。"
        if result.avg_focus >= 70:
            return "智能体 R5：专注度保持在门槛之上，记忆编码效率良好。"
        return "智能体 R5：平均专注偏低，建议下次先做 20 秒深呼吸再开始。"

    # ------------------------------------------------------------------ 休息
    def _show_rest(self, seconds: int, message: str) -> None:
        if self._rest_frame is not None:
            return
        overlay = tk.Frame(self, bg=BG)
        overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        card = tk.Frame(overlay, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center", width=360, height=280)
        tk.Label(card, text="休息一下", bg=PAPER, fg=INK,
                 font=theme.font(18, "bold")).pack(pady=(26, 6))
        tk.Label(card, text=message, bg=PAPER, fg=MUTED, font=theme.font(10),
                 wraplength=300, justify="center").pack(padx=20)
        self._rest_countdown = tk.Label(card, text=f"{seconds}", bg=PAPER, fg=ACCENT,
                                        font=theme.font(30, "bold"))
        self._rest_countdown.pack(pady=(10, 4))
        tk.Label(card, text="闭眼、深呼吸，放松肩颈", bg=PAPER, fg=MUTED,
                 font=theme.font(9)).pack()
        CanvasButton(card, "开始休息", lambda: self._start_rest(seconds),
                     width=280, height=40, bg=PAPER).pack(pady=(12, 4))
        CanvasButton(card, "跳过，继续答题", self._close_rest, width=280, height=36,
                     bg=PAPER, fill=SOFT, fg=ACCENT).pack()
        self._rest_frame = overlay

    def _start_rest(self, seconds: int) -> None:
        remaining = {"value": seconds}

        def tick() -> None:
            if self._rest_frame is None or not self._rest_countdown.winfo_exists():
                return
            remaining["value"] -= 1
            if remaining["value"] <= 0:
                self._close_rest()
                self.app.toast("休息结束，继续保持专注")
                return
            self._rest_countdown.configure(text=str(remaining["value"]))
            self.after(1000, tick)

        self.after(1000, tick)

    def _close_rest(self) -> None:
        if self._rest_frame is not None:
            self._rest_frame.destroy()
            self._rest_frame = None
        self.session.reset_low_focus()

    # ------------------------------------------------------------------ 退出
    def _restart(self) -> None:
        self._persist_failure()
        if self.kind == "level":
            self.app.show("game", bank=self.bank, level_no=self.level_no, kind="level")
        else:
            self.app.show("review")

    def _exit(self) -> None:
        self._persist_failure()
        self.app.show("levels" if self.kind == "level" else "home")

    def _persist_failure(self) -> None:
        """失败退出时把本次记录写入统计，避免数据丢失。"""
        try:
            if self.session is not None and not self.session.finished:
                self.session.finish()
        except Exception:
            pass

    def destroy(self) -> None:
        self._destroyed = True
        if getattr(self, "fx", None) is not None:
            self.fx.close_all()
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        self._persist_failure()
        self.app.stop_focus()
        super().destroy()
