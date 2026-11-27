from __future__ import annotations

import math
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import messagebox, ttk


LOAD_CHART = ((50, 400), (75, 375), (100, 350), (125, 325), (150, 300))
INITIAL_LOADS = {1: 350, 2: 340, 3: 360}
RADIUS_SPEED = 29.75
HEIGHT_SPEED = 21.25
ROTATION_SPEED = 63.75
BEST_SCORE_PATH = Path.home() / ".crane_operator_1_best_score"
KEY_ACTIONS = {
    "left": "left",
    "a": "left",
    "right": "right",
    "d": "right",
    "up": "up",
    "w": "up",
    "down": "down",
    "s": "down",
    "q": "rotate-left",
    "j": "rotate-left",
    "e": "rotate-right",
    "l": "rotate-right",
}


@dataclass
class Load:
    weight: int
    delivered: bool = False


@dataclass
class Worker:
    x: float
    direction: int


@dataclass
class CraneGame:
    radius: float = 55.0
    height: float = 300.0
    angle: float = 180.0
    loads: dict[int, Load] = field(
        default_factory=lambda: {
            load_id: Load(weight) for load_id, weight in INITIAL_LOADS.items()
        }
    )
    attached_load_id: int | None = None
    deliveries: int = 0
    score: int = 0
    remaining_seconds: float = 180.0
    paused: bool = False
    ended: bool = False
    end_reason: str | None = None
    status: str = "Select a staging load and move it to the building."
    workers: list[Worker] = field(
        default_factory=lambda: [Worker(52.0, 1), Worker(76.0, -1)]
    )

    @property
    def position(self) -> tuple[float, float]:
        radians = math.radians(self.angle)
        return self.radius * math.cos(radians), self.radius * math.sin(radians)

    @property
    def attached_load(self) -> Load | None:
        if self.attached_load_id is None:
            return None
        return self.loads[self.attached_load_id]

    @property
    def rated_capacity(self) -> int:
        capacity = LOAD_CHART[0][1]
        for chart_radius, chart_capacity in LOAD_CHART:
            if self.radius >= chart_radius:
                capacity = chart_capacity
        return capacity

    @property
    def capacity_percent(self) -> float:
        if self.attached_load is None:
            return 0.0
        return self.attached_load.weight / self.rated_capacity * 100

    def in_staging_zone(self) -> bool:
        x, y = self.position
        return -75 <= x <= -45 and -20 <= y <= 20 and self.height <= 80

    def in_building_zone(self) -> bool:
        x, y = self.position
        return 45 <= x <= 85 and -20 <= y <= 20 and self.height <= 80

    def set_load_weight(self, load_id: int, weight: int) -> bool:
        load = self.loads.get(load_id)
        if (
            load is None
            or load.delivered
            or type(weight) is not int
            or weight < 300
            or weight > 400
            or (weight - 300) % 10 != 0
        ):
            return False
        load.weight = weight
        if self.attached_load_id == load_id and self.capacity_percent >= 100:
            self._end("tip", "Tip danger - crane capacity exceeded.")
        return True

    def toggle_load(self) -> bool:
        if self.paused or self.ended:
            return False

        if self.attached_load_id is not None:
            if not self.in_building_zone():
                self.status = "Move lower into the marked building zone before dropping."
                return False
            if self._worker_collision():
                self._end("worker", "The load struck a construction worker.")
                return False

            load_id = self.attached_load_id
            self.loads[load_id].delivered = True
            self.attached_load_id = None
            self.deliveries += 1
            self.score += 100 + math.floor(self.remaining_seconds) * 10
            self.status = f"Load {load_id} delivered successfully."
            if self.deliveries == len(self.loads):
                self._end("win", f"All loads delivered. Final score: {self.score}.")
            return True

        if not self.in_staging_zone():
            self.status = "Lower the hook into the staging zone to pick up a load."
            return False

        next_load = next(
            (
                load_id
                for load_id, load in self.loads.items()
                if not load.delivered
            ),
            None,
        )
        if next_load is None:
            return False

        self.attached_load_id = next_load
        self.status = f"Load {next_load} attached: {self.loads[next_load].weight} lb."
        if self.capacity_percent >= 100:
            self._end("tip", "Tip danger - crane capacity exceeded.")
        return True

    def toggle_pause(self) -> bool:
        if self.ended:
            return False
        self.paused = not self.paused
        self.status = "Paused." if self.paused else "Round resumed."
        return self.paused

    def reset(self) -> None:
        weights = {load_id: load.weight for load_id, load in self.loads.items()}
        self.radius = 55.0
        self.height = 300.0
        self.angle = 180.0
        self.loads = {
            load_id: Load(weight) for load_id, weight in weights.items()
        }
        self.attached_load_id = None
        self.deliveries = 0
        self.score = 0
        self.remaining_seconds = 180.0
        self.paused = False
        self.ended = False
        self.end_reason = None
        self.status = "Select a staging load and move it to the building."
        self.workers = [Worker(52.0, 1), Worker(76.0, -1)]

    def step(self, actions: set[str], elapsed: float) -> None:
        if self.paused or self.ended:
            return
        elapsed = max(0.0, min(elapsed, 0.05))
        if elapsed == 0:
            return

        self.remaining_seconds = max(0.0, self.remaining_seconds - elapsed)
        if self.remaining_seconds == 0:
            self._end(
                "time",
                f"The round ended before all loads were delivered. Final score: {self.score}.",
            )
            return

        if "left" in actions:
            self.radius = max(50.0, self.radius - RADIUS_SPEED * elapsed)
        if "right" in actions:
            self.radius = min(150.0, self.radius + RADIUS_SPEED * elapsed)
        if "down" in actions:
            self.height = max(0.0, self.height - HEIGHT_SPEED * elapsed)
        if "up" in actions:
            self.height = min(300.0, self.height + HEIGHT_SPEED * elapsed)
        if "rotate-left" in actions:
            self.angle = (self.angle - ROTATION_SPEED * elapsed) % 360
        if "rotate-right" in actions:
            self.angle = (self.angle + ROTATION_SPEED * elapsed) % 360

        for worker in self.workers:
            worker.x += worker.direction * 10.0 * elapsed
            if worker.x >= 82.0:
                worker.x = 82.0
                worker.direction = -1
            elif worker.x <= 48.0:
                worker.x = 48.0
                worker.direction = 1

        if self.attached_load_id is not None and self._worker_collision():
            self._end("worker", "The load struck a construction worker.")
            return
        if self.attached_load is not None and self.capacity_percent >= 100:
            self._end("tip", "Tip danger - crane capacity exceeded.")

    def _worker_collision(self) -> bool:
        if self.attached_load_id is None or self.height > 14:
            return False
        x, y = self.position
        return any(
            abs(x - worker.x) <= 4 and abs(y) <= 8 for worker in self.workers
        )

    def _end(self, reason: str, status: str) -> None:
        self.ended = True
        self.paused = True
        self.end_reason = reason
        self.status = status


class CraneOperatorApp:
    COLORS = {
        "ink": "#17243a",
        "steel": "#536579",
        "steel_dark": "#34495e",
        "yellow": "#f2bf26",
        "orange": "#dd7d25",
        "green": "#43a047",
        "warning": "#d89216",
        "paper": "#edf3f5",
        "line": "#cbd6dc",
    }

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.game = CraneGame()
        self.keys: set[str] = set()
        self.pressed_keys: set[str] = set()
        self.button_actions: set[str] = set()
        self.best_score = self._read_best_score()
        self.end_dialog: tk.Toplevel | None = None
        self._end_dialog_pending = False
        self._tip_started: float | None = None
        self._last_frame = 0.0
        self._load_variables: dict[int, tk.IntVar] = {}

        self.root.title("Crane Operator 1")
        self.root.geometry("1280x820")
        self.root.minsize(1000, 720)
        self.root.configure(bg=self.COLORS["paper"])
        self._configure_style()
        self._build_window()
        self._bind_keyboard()
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)
        self._refresh()
        self._schedule_frame()

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=self.COLORS["paper"])
        style.configure("TLabel", background=self.COLORS["paper"], foreground=self.COLORS["ink"])
        style.configure("TLabelframe", background=self.COLORS["paper"])
        style.configure(
            "TLabelframe.Label",
            background=self.COLORS["paper"],
            foreground=self.COLORS["ink"],
            font=("Segoe UI", 10, "bold"),
        )
        style.configure("Title.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Value.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Status.TLabel", wraplength=220)
        style.configure("TButton", padding=(8, 6))

    def _build_window(self) -> None:
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=0)

        left = ttk.Frame(self.root, padding=(12, 12, 6, 6))
        left.grid(row=0, column=0, sticky="nsew")
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        chart_frame = ttk.LabelFrame(left, text="Load chart", padding=8)
        chart_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        chart_frame.columnconfigure(0, weight=1)
        chart_frame.columnconfigure(1, weight=1)
        ttk.Label(chart_frame, text="Radius").grid(row=0, column=0, sticky="w")
        ttk.Label(chart_frame, text="Capacity").grid(row=0, column=1, sticky="e")
        for row, (radius, capacity) in enumerate(LOAD_CHART, start=1):
            ttk.Label(chart_frame, text=f"{radius} ft").grid(
                row=row, column=0, sticky="w", pady=2
            )
            ttk.Label(chart_frame, text=f"{capacity} lb").grid(
                row=row, column=1, sticky="e", pady=2
            )

        side_frame = ttk.LabelFrame(left, text="Side view", padding=6)
        side_frame.grid(row=1, column=0, sticky="nsew")
        side_frame.rowconfigure(0, weight=1)
        side_frame.columnconfigure(0, weight=1)
        self.side_canvas = tk.Canvas(
            side_frame,
            width=235,
            height=390,
            bg="#eaf3f6",
            highlightthickness=1,
            highlightbackground=self.COLORS["line"],
        )
        self.side_canvas.grid(row=0, column=0, sticky="nsew")

        map_frame = ttk.LabelFrame(
            self.root, text="Construction yard - overhead map", padding=6
        )
        map_frame.grid(row=0, column=1, sticky="nsew", pady=(12, 6))
        map_frame.columnconfigure(0, weight=1)
        map_frame.rowconfigure(0, weight=1)
        self.map_canvas = tk.Canvas(
            map_frame,
            width=680,
            height=560,
            bg="#eaf1f3",
            highlightthickness=1,
            highlightbackground=self.COLORS["line"],
        )
        self.map_canvas.grid(row=0, column=0, sticky="nsew")

        status = ttk.Frame(self.root, padding=(6, 12, 12, 6))
        status.grid(row=0, column=2, sticky="nsew")
        status.columnconfigure(0, weight=1)
        self._build_status(status)

        controls = ttk.LabelFrame(self.root, text="Controls and load settings", padding=8)
        controls.grid(
            row=1, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 12)
        )
        controls.columnconfigure(0, weight=2)
        controls.columnconfigure(1, weight=3)
        controls.columnconfigure(2, weight=1)
        self._build_controls(controls)

    def _build_status(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Round status", style="Title.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        self.timer_label = self._status_item(parent, "Time", "03:00", 1)
        self.score_label = self._status_item(parent, "Score", "0000", 2)
        self.best_label = self._status_item(parent, "Best score", str(self.best_score), 3)
        self.capacity_label = self._status_item(parent, "Capacity", "0.0%", 4)
        self.capacity_bar = ttk.Progressbar(parent, maximum=100, mode="determinate")
        self.capacity_bar.grid(row=5, column=0, sticky="ew", pady=(0, 8))
        self.capacity_note = ttk.Label(parent, text="Normal - no load attached")
        self.capacity_note.grid(row=6, column=0, sticky="w", pady=(0, 12))

        position_frame = ttk.LabelFrame(parent, text="Hook position", padding=8)
        position_frame.grid(row=7, column=0, sticky="ew", pady=(0, 10))
        self.position_label = ttk.Label(position_frame, text="")
        self.position_label.grid(row=0, column=0, sticky="w")
        self.deliveries_label = ttk.Label(parent, text="Deliveries: 0 / 3")
        self.deliveries_label.grid(row=8, column=0, sticky="w", pady=(0, 8))
        ttk.Label(parent, text="Status message").grid(row=9, column=0, sticky="w")
        self.message_label = ttk.Label(
            parent, text=self.game.status, style="Status.TLabel", wraplength=220
        )
        self.message_label.grid(row=10, column=0, sticky="ew", pady=(2, 12))

        self.pause_button = ttk.Button(parent, text="Pause", command=self._toggle_pause)
        self.pause_button.grid(row=11, column=0, sticky="ew", pady=3)
        self.restart_button = ttk.Button(
            parent, text="Restart round", command=self._confirm_or_reset
        )
        self.restart_button.grid(row=12, column=0, sticky="ew", pady=3)

    @staticmethod
    def _status_item(
        parent: ttk.Frame, title: str, value: str, row: int
    ) -> ttk.Label:
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text=title).grid(row=0, column=0, sticky="w")
        value_label = ttk.Label(frame, text=value, style="Value.TLabel")
        value_label.grid(row=1, column=0, sticky="w")
        return value_label

    def _build_controls(self, parent: ttk.LabelFrame) -> None:
        movement = ttk.Frame(parent)
        movement.grid(row=0, column=0, sticky="w", padx=(0, 10))
        for column in range(4):
            movement.columnconfigure(column, weight=1)

        buttons = (
            ("A / Left\nTrolley left", "left", 0, 0),
            ("D / Right\nTrolley right", "right", 0, 1),
            ("S / Down\nLower hook", "down", 0, 2),
            ("W / Up\nRaise hook", "up", 0, 3),
            ("Q / J\nRotate left", "rotate-left", 1, 0),
            ("E / L\nRotate right", "rotate-right", 1, 1),
        )
        for text, action, row, column in buttons:
            button = ttk.Button(movement, text=text, takefocus=True)
            button.grid(row=row, column=column, sticky="ew", padx=2, pady=2)
            button.bind(
                "<ButtonPress-1>",
                lambda event, key=action: self.button_actions.add(key),
            )
            button.bind(
                "<ButtonRelease-1>",
                lambda event, key=action: self.button_actions.discard(key),
            )
            button.bind(
                "<Leave>",
                lambda event, key=action: self.button_actions.discard(key),
            )

        action_frame = ttk.Frame(parent)
        action_frame.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        action_frame.columnconfigure(0, weight=1)
        ttk.Button(
            action_frame, text="F / Space - Pick up or drop", command=self._toggle_load
        ).grid(row=0, column=0, sticky="ew", pady=2)
        ttk.Label(action_frame, text="P - Pause / resume   R - Restart").grid(
            row=1, column=0, sticky="w", pady=3
        )
        ttk.Label(action_frame, text="Lower hook to the marked pickup/drop zone.").grid(
            row=2, column=0, sticky="w", pady=3
        )

        sliders = ttk.Frame(parent)
        sliders.grid(row=0, column=1, sticky="ew", padx=8)
        for column in range(3):
            sliders.columnconfigure(column, weight=1)
        for load_id, initial_weight in INITIAL_LOADS.items():
            slider_frame = ttk.Frame(sliders)
            slider_frame.grid(row=0, column=load_id - 1, sticky="ew", padx=4)
            slider_frame.columnconfigure(0, weight=1)
            ttk.Label(slider_frame, text=f"Load {load_id}").grid(
                row=0, column=0, sticky="w"
            )
            variable = tk.IntVar(value=initial_weight)
            self._load_variables[load_id] = variable
            scale = tk.Scale(
                slider_frame,
                from_=300,
                to=400,
                resolution=10,
                orient=tk.HORIZONTAL,
                showvalue=False,
                variable=variable,
                command=lambda value, current_id=load_id: self._on_load_weight(
                    current_id, value
                ),
                takefocus=True,
                length=150,
            )
            scale.grid(row=1, column=0, sticky="ew")
            value_label = ttk.Label(slider_frame, text=f"{initial_weight} lb")
            value_label.grid(row=2, column=0, sticky="w")
            setattr(self, f"load_{load_id}_value_label", value_label)

    def _bind_keyboard(self) -> None:
        self.root.bind_all("<KeyPress>", self._on_key_press, add="+")
        self.root.bind_all("<KeyRelease>", self._on_key_release, add="+")
        self.root.bind_all("<FocusOut>", self._clear_keys, add="+")

    def _on_key_press(self, event: tk.Event) -> str | None:
        key = str(event.keysym)
        normalized = key.lower()
        if normalized in self.pressed_keys:
            return "break"
        self.pressed_keys.add(normalized)
        if normalized in KEY_ACTIONS:
            self.keys.add(normalized)
            return "break"
        if normalized in {"f", "space"}:
            self._toggle_load()
            return "break"
        if normalized == "p":
            self._toggle_pause()
            return "break"
        if normalized == "r":
            self._confirm_or_reset()
            return "break"
        return None

    def _on_key_release(self, event: tk.Event) -> None:
        normalized = str(event.keysym).lower()
        self.pressed_keys.discard(normalized)
        self.keys.discard(normalized)

    def _clear_keys(self, event: tk.Event) -> None:
        focused_widget = self.root.focus_displayof()
        if focused_widget is not None and focused_widget.winfo_toplevel() == self.root:
            return
        self.keys.clear()
        self.pressed_keys.clear()
        self.button_actions.clear()

    def _toggle_pause(self) -> None:
        self.game.toggle_pause()
        self._refresh()

    def _toggle_load(self) -> None:
        self.game.toggle_load()
        self._refresh()
        if self.game.ended:
            self._complete_round()

    def _confirm_or_reset(self) -> None:
        if self.game.ended:
            self._reset()
        elif self.game.score or self.game.attached_load_id is not None:
            if messagebox.askyesno(
                "Restart round", "Restart the current round?", parent=self.root
            ):
                self._reset()
        else:
            self._reset()

    def _reset(self) -> None:
        if self.end_dialog is not None and self.end_dialog.winfo_exists():
            self.end_dialog.destroy()
        self.end_dialog = None
        self._end_dialog_pending = False
        self._tip_started = None
        self.keys.clear()
        self.pressed_keys.clear()
        self.button_actions.clear()
        self.game.reset()
        self._refresh()

    def _on_load_weight(self, load_id: int, raw_value: str) -> None:
        try:
            weight = int(float(raw_value))
        except ValueError:
            self.game.status = "Invalid load weight was ignored."
            self._refresh()
            return
        if not self.game.set_load_weight(load_id, weight):
            self.game.status = "Invalid load weight was ignored."
        else:
            label = getattr(self, f"load_{load_id}_value_label")
            label.configure(text=f"{weight} lb")
            self.game.status = f"Load {load_id} set to {weight} lb."
        self._refresh()
        if self.game.ended:
            self._complete_round()

    def _read_best_score(self) -> int:
        try:
            score = int(BEST_SCORE_PATH.read_text(encoding="utf-8").strip())
            return max(0, score)
        except FileNotFoundError:
            return 0
        except (OSError, ValueError) as error:
            self.game.status = f"Saved best score unavailable: {error}"
            return 0

    def _save_best_score(self) -> None:
        if self.game.score <= self.best_score:
            return
        self.best_score = self.game.score
        try:
            BEST_SCORE_PATH.write_text(str(self.best_score), encoding="utf-8")
        except OSError as error:
            self.game.status += f" Best score could not be saved: {error}"

    def _schedule_frame(self) -> None:
        self.root.after(33, self._frame)

    def _frame(self) -> None:
        now = self.root.tk.call("clock", "milliseconds") / 1000
        elapsed = 0.033 if not self._last_frame else now - self._last_frame
        self._last_frame = now
        active_actions = {KEY_ACTIONS[key] for key in self.keys if key in KEY_ACTIONS}
        self.game.step(active_actions | self.button_actions, elapsed)
        self._refresh()
        if self.game.ended:
            self._complete_round()
        self._schedule_frame()

    def _complete_round(self) -> None:
        if not self.game.ended or self._end_dialog_pending or self.end_dialog is not None:
            return
        self._save_best_score()
        if self.game.end_reason == "tip":
            self._tip_started = self.root.tk.call("clock", "milliseconds") / 1000
            self._end_dialog_pending = True
            self.root.after(900, self._show_end_dialog)
        else:
            self._show_end_dialog()

    def _show_end_dialog(self) -> None:
        self._end_dialog_pending = False
        if not self.game.ended or self.end_dialog is not None:
            return
        dialog = tk.Toplevel(self.root)
        self.end_dialog = dialog
        dialog.title("Round complete")
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.configure(bg=self.COLORS["paper"])
        frame = ttk.Frame(dialog, padding=18)
        frame.grid(sticky="nsew")
        titles = {
            "tip": "Crane tipped",
            "worker": "Worker hit",
            "time": "Time expired",
            "win": "All loads delivered",
        }
        ttk.Label(
            frame, text=titles.get(self.game.end_reason, "Round over"), style="Title.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))
        message = self.game.status
        ttk.Label(frame, text=message, wraplength=360).grid(
            row=1, column=0, sticky="w", pady=(0, 12)
        )
        ttk.Label(frame, text=f"Final score: {self.game.score}").grid(
            row=2, column=0, sticky="w", pady=(0, 12)
        )
        ttk.Button(frame, text="Restart round", command=self._reset).grid(
            row=3, column=0, sticky="ew"
        )
        dialog.protocol("WM_DELETE_WINDOW", self._reset)
        dialog.grab_set()
        dialog.focus_force()
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")

    def _refresh(self) -> None:
        game = self.game
        self.timer_label.configure(text=self._format_time(game.remaining_seconds))
        self.score_label.configure(text=f"{game.score:04d}")
        self.best_label.configure(text=f"{self.best_score:04d}")
        self.capacity_label.configure(text=f"{game.capacity_percent:.1f}%")
        self.capacity_bar.configure(value=min(game.capacity_percent, 100))
        if game.capacity_percent >= 100:
            note, color = "Tip danger - capacity exceeded", "#b42318"
        elif game.capacity_percent >= 90:
            note, color = "Warning - capacity at 90% or more", self.COLORS["warning"]
        elif game.attached_load is not None:
            note, color = f"Normal - {game.attached_load.weight} lb attached", self.COLORS["green"]
        else:
            note, color = "Normal - no load attached", self.COLORS["green"]
        self.capacity_note.configure(text=note, foreground=color)
        x, y = game.position
        self.position_label.configure(
            text=(
                f"X: {x:.0f} ft\nY: {y:.0f} ft\nZ: {game.height:.0f} ft\n"
                f"Radius: {game.radius:.0f} ft\nAngle: {game.angle:.0f} deg"
            )
        )
        self.deliveries_label.configure(text=f"Deliveries: {game.deliveries} / 3")
        self.message_label.configure(
            text=("Paused. Press P or Resume." if game.paused and not game.ended else game.status)
        )
        self.pause_button.configure(text="Resume" if game.paused and not game.ended else "Pause")
        self._draw_map()
        self._draw_side_view()

    @staticmethod
    def _format_time(seconds: float) -> str:
        total = max(0, math.ceil(seconds))
        return f"{total // 60:02d}:{total % 60:02d}"

    def _map_transform(self) -> tuple[float, float, float]:
        width = max(self.map_canvas.winfo_width(), 1)
        height = max(self.map_canvas.winfo_height(), 1)
        scale = max(0.1, min((width - 72) / 310, (height - 72) / 310))
        return width / 2, height / 2, scale

    def _map_point(self, x: float, y: float) -> tuple[float, float]:
        center_x, center_y, scale = self._map_transform()
        return center_x + x * scale, center_y - y * scale

    def _draw_map(self) -> None:
        canvas = self.map_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 1)
        height = max(canvas.winfo_height(), 1)
        center_x, center_y, scale = self._map_transform()
        canvas.create_rectangle(0, 0, center_x, height, fill="#b79a72", outline="")
        canvas.create_rectangle(center_x, 0, width, height, fill="#d9e3d6", outline="")
        canvas.create_text(
            12, 12, anchor="nw", text="BROWN WORKSITE", fill="#604e39", font=("Segoe UI", 8, "bold")
        )
        canvas.create_text(
            width - 12,
            12,
            anchor="ne",
            text="CONSTRUCTION GROUND",
            fill="#445c47",
            font=("Segoe UI", 8, "bold"),
        )
        canvas.create_line(center_x, 20, center_x, height - 20, fill="#756d60", dash=(4, 4))

        for radius, _capacity in LOAD_CHART:
            extent = radius * scale
            canvas.create_oval(
                center_x - extent,
                center_y - extent,
                center_x + extent,
                center_y + extent,
                outline="#71808a",
                dash=(2, 4),
                stipple="gray50",
            )
            label_x, label_y = self._map_point(radius, 0)
            canvas.create_text(
                label_x,
                label_y - 9,
                text=f"{radius} ft",
                fill="#586674",
                font=("Segoe UI", 8),
            )

        stage_left, stage_top = self._map_point(-75, 20)
        stage_right, stage_bottom = self._map_point(-45, -20)
        canvas.create_rectangle(
            stage_left,
            stage_top,
            stage_right,
            stage_bottom,
            fill="#ead9b9",
            outline="#765a35",
            width=2,
        )
        canvas.create_text(
            (stage_left + stage_right) / 2,
            stage_top - 13,
            text="STAGING",
            fill=self.COLORS["ink"],
            font=("Segoe UI", 9, "bold"),
        )
        for index, (load_id, load) in enumerate(self.game.loads.items()):
            if load.delivered or load_id == self.game.attached_load_id:
                continue
            load_x = -68 + (index % 2) * 12
            load_y = 9 - (index // 2) * 14
            self._draw_load(canvas, load_x, load_y, f"{load.weight}", "#c78130")

        building_left, building_top = self._map_point(45, 20)
        building_right, building_bottom = self._map_point(85, -20)
        canvas.create_rectangle(
            building_left,
            building_top,
            building_right,
            building_bottom,
            fill="#bdc9bd",
            outline="#526b56",
            width=2,
        )
        canvas.create_text(
            (building_left + building_right) / 2,
            building_top - 13,
            text="BUILDING PLACEMENT",
            fill=self.COLORS["ink"],
            font=("Segoe UI", 9, "bold"),
        )

        for index, load in enumerate(
            item for item in self.game.loads.values() if item.delivered
        ):
            slot_x = 52 + index * 14
            self._draw_load(canvas, slot_x, -8, str(load.weight), "#5b9b61")

        self._draw_crane(canvas)
        for worker_index, worker in enumerate(self.game.workers):
            self._draw_worker(canvas, worker.x, worker_index * -8)
        if self.game.end_reason == "worker":
            x, y = self.game.position
            px, py = self._map_point(x, y)
            self._draw_skull(canvas, px, py - 18)

    def _draw_crane(self, canvas: tk.Canvas) -> None:
        center_x, center_y = self._map_point(0, 0)
        _, _, scale = self._map_transform()
        radius = self.game.radius
        radians = math.radians(self.game.angle)
        axis_x, axis_y = math.cos(radians), -math.sin(radians)
        jib_end_x = center_x + axis_x * 142 * scale
        jib_end_y = center_y + axis_y * 142 * scale
        jib_start_x = center_x - axis_x * 18 * scale
        jib_start_y = center_y - axis_y * 18 * scale
        canvas.create_line(
            jib_start_x,
            jib_start_y,
            jib_end_x,
            jib_end_y,
            fill=self.COLORS["steel_dark"],
            width=12,
        )
        canvas.create_line(
            jib_start_x,
            jib_start_y,
            jib_end_x,
            jib_end_y,
            fill=self.COLORS["yellow"],
            width=8,
        )
        hook_x, hook_y = self._map_point(*self.game.position)
        canvas.create_rectangle(
            hook_x - 7, hook_y - 5, hook_x + 7, hook_y + 5, fill="#34495e", outline="white"
        )
        canvas.create_rectangle(
            center_x - 9,
            center_y - 9,
            center_x + 9,
            center_y + 9,
            fill=self.COLORS["yellow"],
            outline=self.COLORS["steel_dark"],
            width=3,
        )
        canvas.create_text(
            center_x,
            center_y + 21,
            text="CRANE BASE",
            fill=self.COLORS["ink"],
            font=("Segoe UI", 8, "bold"),
        )
        if self.game.attached_load is not None:
            self._draw_load(
                canvas,
                self.game.position[0],
                self.game.position[1],
                str(self.game.attached_load.weight),
                "#d97b32",
            )
        if radius >= 50:
            canvas.create_oval(
                hook_x - 4,
                hook_y - 4,
                hook_x + 4,
                hook_y + 4,
                fill="#b42318" if self.game.capacity_percent >= 100 else "#17243a",
                outline="white",
            )

    def _draw_load(
        self, canvas: tk.Canvas, x: float, y: float, label: str, color: str
    ) -> None:
        px, py = self._map_point(x, y)
        _, _, scale = self._map_transform()
        half = max(7, min(13, scale * 5))
        canvas.create_rectangle(
            px - half, py - half / 2, px + half, py + half / 2, fill=color, outline="#573d24"
        )
        canvas.create_text(px, py, text=label, fill="white", font=("Segoe UI", 7, "bold"))

    def _draw_worker(self, canvas: tk.Canvas, x: float, y: float) -> None:
        px, py = self._map_point(x, y)
        canvas.create_oval(px - 5, py - 12, px + 5, py - 2, fill="#24374a", outline="white")
        canvas.create_rectangle(px - 5, py - 2, px + 5, py + 9, fill="#e08a3a", outline="#60452d")
        canvas.create_line(px - 3, py + 9, px - 6, py + 14, fill="#24374a", width=2)
        canvas.create_line(px + 3, py + 9, px + 6, py + 14, fill="#24374a", width=2)

    @staticmethod
    def _draw_skull(canvas: tk.Canvas, x: float, y: float) -> None:
        canvas.create_oval(x - 9, y - 10, x + 9, y + 7, fill="white", outline="#b42318", width=2)
        canvas.create_oval(x - 5, y - 4, x - 2, y - 1, fill="#17243a", outline="")
        canvas.create_oval(x + 2, y - 4, x + 5, y - 1, fill="#17243a", outline="")
        canvas.create_rectangle(x - 5, y + 5, x + 5, y + 10, fill="white", outline="#b42318")
        for tooth_x in (x - 2, x + 2):
            canvas.create_line(tooth_x, y + 6, tooth_x, y + 9, fill="#b42318")

    def _draw_side_view(self) -> None:
        canvas = self.side_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 1)
        height = max(canvas.winfo_height(), 1)
        ground_y = height - 28
        tower_x = 34
        boom_y = 34
        canvas.create_rectangle(0, ground_y, width, height, fill="#a8b29d", outline="")
        canvas.create_line(0, ground_y, width, ground_y, fill="#71836c", width=3)
        canvas.create_text(8, ground_y + 12, anchor="w", text="GROUND", fill="#445c47")

        tilt = self._tip_angle()
        lean = math.sin(tilt) * 42
        top_x = tower_x + lean
        canvas.create_line(
            tower_x,
            ground_y - 4,
            top_x,
            boom_y + 12,
            fill=self.COLORS["steel_dark"],
            width=15,
        )
        canvas.create_line(
            tower_x,
            ground_y - 4,
            top_x,
            boom_y + 12,
            fill=self.COLORS["yellow"],
            width=9,
        )
        canvas.create_line(
            top_x - 8,
            boom_y,
            width - 12,
            boom_y,
            fill=self.COLORS["steel_dark"],
            width=11,
        )
        canvas.create_line(
            top_x - 8, boom_y, width - 12, boom_y, fill=self.COLORS["yellow"], width=6
        )
        radius_fraction = (self.game.radius - 50) / 100
        trolley_x = top_x + 20 + radius_fraction * max(20, width - top_x - 55)
        canvas.create_rectangle(
            trolley_x - 7, boom_y - 8, trolley_x + 7, boom_y + 8, fill="#34495e"
        )
        hook_y = ground_y - 18 - (self.game.height / 300) * (ground_y - boom_y - 32)
        canvas.create_line(trolley_x, boom_y + 7, trolley_x, hook_y, fill="#17243a", width=2)
        canvas.create_line(trolley_x - 5, hook_y, trolley_x - 5, hook_y + 8, fill="#17243a", width=2)
        canvas.create_arc(
            trolley_x - 5,
            hook_y + 1,
            trolley_x + 7,
            hook_y + 14,
            start=185,
            extent=245,
            style=tk.ARC,
            outline="#17243a",
            width=2,
        )
        if self.game.attached_load is not None:
            load_top = min(ground_y - 20, hook_y + 11)
            canvas.create_rectangle(
                trolley_x - 10,
                load_top,
                trolley_x + 10,
                load_top + 15,
                fill="#d97b32",
                outline="#573d24",
            )
        canvas.create_text(8, 10, anchor="nw", text="TROLLEY / HOOK HEIGHT", fill="#536579")

    def _tip_angle(self) -> float:
        if self.game.end_reason != "tip" or self._tip_started is None:
            return 0.0
        now = self.root.tk.call("clock", "milliseconds") / 1000
        progress = min(1.0, max(0.0, (now - self._tip_started) / 0.9))
        return progress * math.radians(24)


def main() -> None:
    root = tk.Tk()
    CraneOperatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
