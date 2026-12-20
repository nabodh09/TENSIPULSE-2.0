import csv
import json
import math
import os
import time
import tkinter as tk
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# TransiPulse V2X - Single 4-Way Intersection Green Corridor Simulator
# No external image dependencies required (pure Tkinter Canvas).
# ---------------------------------------------------------------------------

CRITICALITY_WEIGHT = {
    "LOW": 1.0,
    "MODERATE": 2.0,
    "CRITICAL": 4.5,
}

# Congestion multiplier reduces effective speed on that approach road
CONGESTION_FACTOR = {
    "LOW": 1.0,       # Free flow (100% of ambulance speed)
    "MODERATE": 0.6,  # Medium traffic (60% of ambulance speed)
    "HIGH": 0.35,     # Heavy congestion (35% of ambulance speed)
}

# Preemption arbitration & early V2X detection thresholds
DETECTION_RANGE_PX = 290.0      # Early V2X detection (~435 meters from center)
PREEMPT_TRIGGER_ETA_SEC = 18.0  # Trigger transition early so Green opens before arrival
ETA_GAP_THRESHOLD_SEC = 10.0    # Moderate can pass first if >= 10s ahead of Critical
CLEARANCE_BUFFER_SEC = 3.0      # Safety clearance buffer between vehicles
MAX_CRITICAL_HOLD_SEC = 25.0    # Max hold time before forcing Critical priority
YELLOW_DURATION_SEC = 2.0       # Safe Amber transition before opposite traffic turns Red
ALL_RED_DURATION_SEC = 1.0      # Brief All-Red clearance buffer before Lane Cleared (Green)

# Scale: 1 pixel = 1.5 meters (so 300 px approach = 450 meters)
METERS_PER_PIXEL = 1.5
# Real-time speed multiplier for smooth visual simulation (1.0 = real time)
SIM_SPEED_MULTIPLIER = 2.0

# Canvas geometry (fits standard laptop screens)
CANVAS_W = 920
CANVAS_H = 720
CX, CY = CANVAS_W // 2, CANVAS_H // 2   # Center of the 4-way intersection
ROAD_HALF = 56                          # Half-width of the road (112 px wide)
STOP_OFFSET = ROAD_HALF + 18            # Stop line distance from center

APPROACHES = ("NORTH", "SOUTH", "EAST", "WEST")

OPPOSITE_ARM: Dict[str, str] = {
    "NORTH": "SOUTH",
    "SOUTH": "NORTH",
    "EAST": "WEST",
    "WEST": "EAST",
}

# Start positions (far ends of each arm), stop lines, and exit positions
START_POS: Dict[str, Tuple[float, float]] = {
    "NORTH": (CX - 28, 30.0),
    "SOUTH": (CX + 28, CANVAS_H - 30.0),
    "EAST":  (CANVAS_W - 30.0, CY - 28),
    "WEST":  (30.0, CY + 28),
}

EXIT_POS: Dict[str, Tuple[float, float]] = {
    "NORTH": (CX - 28, CANVAS_H + 40.0),
    "SOUTH": (CX + 28, -40.0),
    "EAST":  (-40.0, CY - 28),
    "WEST":  (CANVAS_W + 40.0, CY + 28),
}

STOP_LINE_POS: Dict[str, Tuple[float, float]] = {
    "NORTH": (CX - 28, CY - STOP_OFFSET),
    "SOUTH": (CX + 28, CY + STOP_OFFSET),
    "EAST":  (CX + STOP_OFFSET, CY - 28),
    "WEST":  (CX - STOP_OFFSET, CY + 28),
}

SIGNAL_POS: Dict[str, Tuple[float, float]] = {
    "NORTH": (CX - ROAD_HALF - 26, CY - ROAD_HALF - 26),
    "SOUTH": (CX + ROAD_HALF + 26, CY + ROAD_HALF + 26),
    "EAST":  (CX + ROAD_HALF + 26, CY - ROAD_HALF - 26),
    "WEST":  (CX - ROAD_HALF - 26, CY + ROAD_HALF + 26),
}


@dataclass
class ApproachSignal:
    arm: str
    signal: str = "RED"          # RED, YELLOW, GREEN
    congestion: str = "LOW"      # LOW, MODERATE, HIGH
    lcd_text: str = "NORMAL"
    owner_id: Optional[str] = None


@dataclass
class Ambulance:
    amb_id: str
    arm: str                     # NORTH, SOUTH, EAST, WEST
    criticality: str             # CRITICAL, MODERATE, LOW
    speed_kmh: float             # Raw speed entered by user (km/h)
    congestion: str              # LOW, MODERATE, HIGH on this approach
    pos: Tuple[float, float]
    wait_sec: float = 0.0
    cleared: bool = False
    arrived: bool = False
    eta_sec: float = 0.0         # Dynamically calculated ETA to center

    @property
    def effective_speed_mps(self) -> float:
        factor = CONGESTION_FACTOR.get(self.congestion, 1.0)
        return (self.speed_kmh * 1000.0 / 3600.0) * factor

    @property
    def effective_speed_px_per_sec(self) -> float:
        return (self.effective_speed_mps / METERS_PER_PIXEL) * SIM_SPEED_MULTIPLIER


def dist(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def calculate_eta_sec(amb: Ambulance) -> float:
    """Estimate time (in seconds) from current position to the intersection center."""
    if amb.cleared or amb.arrived:
        return 0.0
    d_meters = dist(amb.pos, (CX, CY)) * METERS_PER_PIXEL
    eff_mps = max(amb.effective_speed_mps, 0.5)
    return d_meters / eff_mps


def build_ambulance(amb_id: str, arm: str, criticality: str, speed_kmh: float, congestion: str) -> Ambulance:
    arm = arm.upper()
    if arm not in APPROACHES:
        arm = "WEST"
    criticality = criticality.upper()
    if criticality not in CRITICALITY_WEIGHT:
        criticality = "MODERATE"
    congestion = congestion.upper()
    if congestion not in CONGESTION_FACTOR:
        congestion = "LOW"
    speed_kmh = max(10.0, float(speed_kmh))

    amb = Ambulance(
        amb_id=amb_id,
        arm=arm,
        criticality=criticality,
        speed_kmh=speed_kmh,
        congestion=congestion,
        pos=START_POS[arm],
    )
    amb.eta_sec = calculate_eta_sec(amb)
    return amb


def setup_simulation_inputs() -> Tuple[List[Ambulance], Dict[str, str]]:
    print("=" * 64)
    print("   TRANSI_PULSE: V2X 4-WAY INTERSECTION PRIORITY SIMULATOR")
    print("=" * 64)
    print("Presets: [Press Enter] Interactive | 'demo' | 'close' | 'single'")
    mode = input("Select mode: ").strip().lower()

    default_cong = {a: "LOW" for a in APPROACHES}

    if mode == "demo":
        print("\n[DEMO]: AMB-1 (MODERATE, WEST, 70 km/h, LOW congestion) vs")
        print("        AMB-2 (CRITICAL, NORTH, 45 km/h, HIGH congestion).")
        print("ETAs are calculated automatically from speed and congestion!")
        ambs = [
            build_ambulance("AMB-1", "WEST", "MODERATE", 70.0, "LOW"),
            build_ambulance("AMB-2", "NORTH", "CRITICAL", 45.0, "HIGH"),
        ]
        for a in ambs:
            default_cong[a.arm] = a.congestion
        return ambs, default_cong

    if mode == "close":
        print("\n[CLOSE]: AMB-1 (MODERATE, EAST, 60 km/h, LOW) vs")
        print("         AMB-2 (CRITICAL, SOUTH, 60 km/h, LOW) -> Critical preempts!")
        ambs = [
            build_ambulance("AMB-1", "EAST", "MODERATE", 60.0, "LOW"),
            build_ambulance("AMB-2", "SOUTH", "CRITICAL", 60.0, "LOW"),
        ]
        for a in ambs:
            default_cong[a.arm] = a.congestion
        return ambs, default_cong

    if mode == "single":
        print("\n[SINGLE]: AMB-1 (CRITICAL, WEST, 65 km/h, MODERATE congestion).")
        ambs = [build_ambulance("AMB-1", "WEST", "CRITICAL", 65.0, "MODERATE")]
        default_cong["WEST"] = "MODERATE"
        return ambs, default_cong

    # Interactive mode
    while True:
        raw_n = input("\nNumber of ambulances (1-4, default 2): ").strip()
        if not raw_n:
            n = 2
            break
        try:
            n = int(raw_n)
            if 1 <= n <= 4:
                break
        except ValueError:
            pass
        print("Please enter a number from 1 to 4.")

    print("\nApproaches available: NORTH, SOUTH, EAST, WEST")
    print("Congestion levels   : LOW (100% speed), MODERATE (60% speed), HIGH (35% speed)")

    ambs: List[Ambulance] = []
    for i in range(n):
        amb_id = f"AMB-{i + 1}"
        arm = input(f"\n[{amb_id}] Approach arm (NORTH/SOUTH/EAST/WEST): ").strip().upper()
        if arm not in APPROACHES:
            arm = APPROACHES[i % 4]

        crit = "CRITICAL"
        if n >= 2:
            crit = input(f"[{amb_id}] Criticality (CRITICAL/MODERATE/LOW): ").strip().upper()
            if crit not in CRITICALITY_WEIGHT:
                crit = "MODERATE"

        raw_spd = input(f"[{amb_id}] Speed in km/h (default 60): ").strip()
        try:
            speed_kmh = float(raw_spd) if raw_spd else 60.0
        except ValueError:
            speed_kmh = 60.0

        cong = input(f"[{amb_id}] Road congestion on {arm} (LOW/MODERATE/HIGH, default LOW): ").strip().upper()
        if cong not in CONGESTION_FACTOR:
            cong = "LOW"

        default_cong[arm] = cong
        amb = build_ambulance(amb_id, arm, crit, speed_kmh, cong)
        print(f"   -> Calculated ETA from {arm}: {amb.eta_sec:.1f} sec "
              f"(effective speed: {amb.effective_speed_mps:.1f} m/s)")
        ambs.append(amb)

    return ambs, default_cong


class TransiPulse4WaySim:
    def __init__(self, root: tk.Tk, ambulances: list, arm_congestion: dict):
        self.root = root
        self.root.title("TransiPulse V2X - 4-Way Intersection Green Corridor Simulator")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.canvas = tk.Canvas(root, width=CANVAS_W, height=CANVAS_H, bg="#1e2a20", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT)

        right_panel = tk.Frame(root, bg="#0d1117", width=340)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        tk.Label(
            right_panel, text="TRANSI_PULSE LIVE ARBITRATION",
            bg="#0f172a", fg="#38bdf8", font=("Helvetica", 10, "bold"), pady=8
        ).pack(fill=tk.X)

        self.eta_box = tk.Text(
            right_panel, width=42, height=13, bg="#111827", fg="#e2e8f0",
            font=("Consolas", 9), relief=tk.FLAT, padx=8, pady=6
        )
        self.eta_box.pack(fill=tk.X, padx=4, pady=(4, 2))

        tk.Label(
            right_panel, text="EVENT LOG",
            bg="#0f172a", fg="#94a3b8", font=("Helvetica", 9, "bold"), pady=4
        ).pack(fill=tk.X)

        self.log_box = tk.Text(
            right_panel, width=42, height=28, bg="#0d1117", fg="#c9d1d9",
            font=("Consolas", 9), relief=tk.FLAT, padx=8, pady=6
        )
        self.log_box.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self.ambulances = ambulances
        self.signals: Dict[str, ApproachSignal] = {
            arm: ApproachSignal(arm=arm, congestion=arm_congestion.get(arm, "LOW"))
            for arm in APPROACHES
        }

        self.normal_cycle = ["NORTH", "EAST", "SOUTH", "WEST"]
        self.normal_idx = 0
        self.normal_timer = 0.0
        self.normal_phase = "GREEN"

        self.sim_time = 0.0
        self.wave_pulse = 0.0
        self.active_owner_arm: Optional[str] = None
        self.transition_phase = "IDLE"   # IDLE -> YELLOW -> ALL_RED -> GREEN
        self.transition_timer = 0.0
        self.pending_owner_arm: Optional[str] = None
        self.detected_ids = set()
        self.last_tick = time.monotonic()
        self.events: List[Dict] = []

        self.log("Simulation started. Early V2X detection active.")
        for a in self.ambulances:
            self.log(f"{a.amb_id} ({a.criticality}) on {a.arm}: {a.speed_kmh:.0f} km/h, "
                     f"cong={a.congestion}, ETA={a.eta_sec:.1f}s")

        self._schedule_tick()

    def log(self, msg: str) -> None:
        line = f"[{self.sim_time:5.1f}s] {msg}\n"
        self.log_box.insert(tk.END, line)
        self.log_box.see(tk.END)
        self.events.append({"time_sec": round(self.sim_time, 2), "event": msg})

    def _arbitrate(self, contenders: list) -> Optional[Ambulance]:
        if not contenders:
            return None
        if len(contenders) == 1:
            return contenders[0]

        criticals = [a for a in contenders if a.criticality == "CRITICAL"]
        others = [a for a in contenders if a.criticality != "CRITICAL"]

        if criticals and others:
            c_amb = min(criticals, key=lambda a: a.eta_sec)
            m_amb = min(others, key=lambda a: a.eta_sec)

            # Opportunistic pass if lower-criticality vehicle is much closer
            if (
                (m_amb.eta_sec + CLEARANCE_BUFFER_SEC) < c_amb.eta_sec
                and (c_amb.eta_sec - m_amb.eta_sec) >= ETA_GAP_THRESHOLD_SEC
                and c_amb.wait_sec < MAX_CRITICAL_HOLD_SEC
            ):
                return m_amb
            return c_amb

        return max(
            contenders,
            key=lambda a: (CRITICALITY_WEIGHT.get(a.criticality, 1.0) / max(a.eta_sec, 0.5))
            + 0.05 * a.wait_sec,
        )

    def _step(self) -> None:
        now = time.monotonic()
        dt = min(0.15, max(0.03, now - self.last_tick))
        self.last_tick = now
        self.sim_time += dt
        self.wave_pulse = (self.wave_pulse + dt * 50) % 70

        # Early V2X detection & ETA calculation
        contenders: List[Ambulance] = []
        for amb in self.ambulances:
            if not amb.arrived and not amb.cleared:
                amb.eta_sec = calculate_eta_sec(amb)
                d_center = dist(amb.pos, (CX, CY))
                if d_center <= DETECTION_RANGE_PX or amb.eta_sec <= PREEMPT_TRIGGER_ETA_SEC:
                    if amb.amb_id not in self.detected_ids:
                        self.detected_ids.add(amb.amb_id)
                        self.log(
                            f"EARLY DETECT -> {amb.amb_id} ({amb.arm}) at "
                            f"{d_center * METERS_PER_PIXEL:.0f}m (ETA {amb.eta_sec:.1f}s)"
                        )
                    contenders.append(amb)

        # Arbitrate & run systematic AMBER -> ALL_RED -> LANE CLEARED (GREEN)
        winner = self._arbitrate(contenders)
        if winner is not None:
            opp_arm = OPPOSITE_ARM[winner.arm]
            if self.active_owner_arm != winner.arm and self.pending_owner_arm != winner.arm:
                self.pending_owner_arm = winner.arm
                if self.signals[opp_arm].signal == "GREEN":
                    self.transition_phase = "YELLOW"
                    self.transition_timer = YELLOW_DURATION_SEC
                    self.log(
                        f"AMBER PHASE -> {opp_arm} YELLOW ({YELLOW_DURATION_SEC:.1f}s) "
                        f"ahead of {winner.amb_id}"
                    )
                else:
                    self.transition_phase = "ALL_RED"
                    self.transition_timer = ALL_RED_DURATION_SEC
                    self.log(f"ALL-RED BUFFER ({ALL_RED_DURATION_SEC:.1f}s) -> Clearing {opp_arm}")

            if self.transition_phase == "YELLOW":
                self.transition_timer -= dt
                for arm, sig in self.signals.items():
                    sig.owner_id = None
                    if arm == winner.arm:
                        sig.signal = "RED"
                        sig.lcd_text = "PREPARE GO"
                    elif arm == opp_arm:
                        sig.signal = "YELLOW"
                        sig.lcd_text = f"AMBER ETA {winner.eta_sec:.1f}s"
                    else:
                        sig.signal = "RED"
                        sig.lcd_text = "HOLD - V2X"

                if self.transition_timer <= 0.0:
                    self.transition_phase = "ALL_RED"
                    self.transition_timer = ALL_RED_DURATION_SEC
                    self.signals[opp_arm].signal = "RED"
                    self.signals[opp_arm].lcd_text = "RED - YIELD AMB"
                    self.log(f"ALL-RED BUFFER ({ALL_RED_DURATION_SEC:.1f}s) -> {opp_arm} RED")

            elif self.transition_phase == "ALL_RED":
                self.transition_timer -= dt
                for arm, sig in self.signals.items():
                    sig.owner_id = None
                    sig.signal = "RED"
                    if arm == opp_arm:
                        sig.lcd_text = f"RED ETA {winner.eta_sec:.1f}s"
                    elif arm == winner.arm:
                        sig.lcd_text = "PREPARE GO"
                    else:
                        sig.lcd_text = "HOLD - V2X"

                if self.transition_timer <= 0.0:
                    self.transition_phase = "GREEN"
                    self.pending_owner_arm = None

            if self.transition_phase == "GREEN":
                if self.active_owner_arm != winner.arm:
                    self.log(
                        f"LANE CLEARED -> {winner.arm} GREEN for {winner.amb_id} "
                        f"({winner.criticality}, ETA {winner.eta_sec:.1f}s)"
                    )
                self.active_owner_arm = winner.arm
                for arm, sig in self.signals.items():
                    if arm == winner.arm:
                        sig.signal = "GREEN"
                        sig.owner_id = winner.amb_id
                        sig.lcd_text = f"CLEARED {winner.amb_id}"
                    elif arm == opp_arm:
                        sig.signal = "RED"
                        sig.owner_id = None
                        sig.lcd_text = f"RED ETA {winner.eta_sec:.1f}s"
                    else:
                        sig.signal = "RED"
                        sig.owner_id = None
                        sig.lcd_text = "HOLD - V2X"
        else:
            if self.active_owner_arm is not None or self.transition_phase != "IDLE":
                self.log("Corridor cleared -> Restoring normal 4-way cycle.")
                self.active_owner_arm = None
                self.pending_owner_arm = None
                self.transition_phase = "IDLE"
                self.transition_timer = 0.0
                self.normal_phase = "GREEN"
                self.normal_timer = 0.0

            self.normal_timer += dt
            if self.normal_phase == "GREEN" and self.normal_timer >= 3.0:
                self.normal_timer = 0.0
                self.normal_phase = "YELLOW"
            elif self.normal_phase == "YELLOW" and self.normal_timer >= 1.5:
                self.normal_timer = 0.0
                self.normal_phase = "GREEN"
                self.normal_idx = (self.normal_idx + 1) % len(self.normal_cycle)

            active_arm = self.normal_cycle[self.normal_idx]
            for arm, sig in self.signals.items():
                sig.owner_id = None
                if arm == active_arm:
                    sig.signal = self.normal_phase
                    sig.lcd_text = "NORMAL" if self.normal_phase == "GREEN" else "AMBER"
                else:
                    sig.signal = "RED"
                    sig.lcd_text = "NORMAL"

        # Move ambulances along their arm
        for amb in self.ambulances:
            if amb.arrived:
                continue

            if not amb.cleared:
                target = (CX, CY)
                stop_pt = STOP_LINE_POS[amb.arm]
                d_stop = dist(amb.pos, stop_pt)
                d_center = dist(amb.pos, target)

                sig = self.signals[amb.arm]
                blocked = (
                    d_stop < 22.0
                    and d_center > ROAD_HALF
                    and not (sig.signal == "GREEN" and sig.owner_id == amb.amb_id)
                )

                if blocked:
                    amb.wait_sec += dt
                else:
                    step = min(d_center, amb.effective_speed_px_per_sec * dt)
                    nx = amb.pos[0] + (target[0] - amb.pos[0]) / max(d_center, 1.0) * step
                    ny = amb.pos[1] + (target[1] - amb.pos[1]) / max(d_center, 1.0) * step
                    amb.pos = (nx, ny)
                    if dist(amb.pos, target) <= 18.0:
                        amb.cleared = True
                        amb.eta_sec = 0.0
                        self.log(f"{amb.amb_id} cleared the 4-way junction from {amb.arm}!")
            else:
                exit_pt = EXIT_POS[amb.arm]
                d_exit = dist(amb.pos, exit_pt)
                if d_exit <= 15.0:
                    amb.arrived = True
                    self.log(f"{amb.amb_id} exited corridor.")
                else:
                    step = min(d_exit, amb.effective_speed_px_per_sec * dt)
                    nx = amb.pos[0] + (exit_pt[0] - amb.pos[0]) / max(d_exit, 1.0) * step
                    ny = amb.pos[1] + (exit_pt[1] - amb.pos[1]) / max(d_exit, 1.0) * step
                    amb.pos = (nx, ny)

        self._update_eta_panel()
        self._render()
        self._schedule_tick()

    def _update_eta_panel(self) -> None:
        self.eta_box.delete("1.0", tk.END)
        self.eta_box.insert(tk.END, "CALCULATED ETAs (SPEED + CONGESTION)\n")
        self.eta_box.insert(tk.END, "-" * 40 + "\n")
        for amb in self.ambulances:
            status = "CLEARED" if amb.cleared else f"ETA {amb.eta_sec:4.1f}s"
            if amb.arrived:
                status = "EXITED"
            self.eta_box.insert(
                tk.END,
                f"{amb.amb_id} [{amb.arm:<5}] {amb.criticality:<8}\n"
                f"  Speed: {amb.speed_kmh:4.0f} km/h | Cong: {amb.congestion:<8}\n"
                f"  Status: {status} | Wait: {amb.wait_sec:3.1f}s\n\n"
            )

    def _render(self) -> None:
        c = self.canvas
        c.delete("all")

        # Background greenery
        c.create_rectangle(0, 0, CANVAS_W, CANVAS_H, fill="#243426", outline="")

        # Single 4-way asphalt road
        c.create_rectangle(CX - ROAD_HALF, 0, CX + ROAD_HALF, CANVAS_H, fill="#1f2937", outline="#334155", width=2)
        c.create_rectangle(0, CY - ROAD_HALF, CANVAS_W, CY + ROAD_HALF, fill="#1f2937", outline="#334155", width=2)
        # Clear intersection box
        c.create_rectangle(CX - ROAD_HALF, CY - ROAD_HALF, CX + ROAD_HALF, CY + ROAD_HALF, fill="#1f2937", outline="")

        # Center dashed lane dividers
        c.create_line(CX, 0, CX, CY - ROAD_HALF, fill="#facc15", width=2, dash=(10, 10))
        c.create_line(CX, CY + ROAD_HALF, CX, CANVAS_H, fill="#facc15", width=2, dash=(10, 10))
        c.create_line(0, CY, CX - ROAD_HALF, CY, fill="#facc15", width=2, dash=(10, 10))
        c.create_line(CX + ROAD_HALF, CY, CANVAS_W, CY, fill="#facc15", width=2, dash=(10, 10))

        # Stop lines
        c.create_line(CX - ROAD_HALF, CY - STOP_OFFSET, CX, CY - STOP_OFFSET, fill="#f8fafc", width=4)
        c.create_line(CX, CY + STOP_OFFSET, CX + ROAD_HALF, CY + STOP_OFFSET, fill="#f8fafc", width=4)
        c.create_line(CX + STOP_OFFSET, CY - ROAD_HALF, CX + STOP_OFFSET, CY, fill="#f8fafc", width=4)
        c.create_line(CX - STOP_OFFSET, CY, CX - STOP_OFFSET, CY + ROAD_HALF, fill="#f8fafc", width=4)

        # Arm direction labels & congestion badges
        label_coords = {
            "NORTH": (CX - 120, 32),
            "SOUTH": (CX + 120, CANVAS_H - 32),
            "EAST":  (CANVAS_W - 88, CY - 84),
            "WEST":  (88, CY + 84),
        }
        cong_color = {"LOW": "#22c55e", "MODERATE": "#f59e0b", "HIGH": "#ef4444"}
        for arm in APPROACHES:
            lx, ly = label_coords[arm]
            cg = self.signals[arm].congestion
            c.create_rectangle(lx - 72, ly - 16, lx + 72, ly + 16, fill="#0f172a", outline=cong_color[cg], width=2)
            c.create_text(lx, ly, text=f"{arm} | CONG: {cg}", fill="#f8fafc", font=("Helvetica", 8, "bold"))

        # Center hub label
        c.create_oval(CX - 22, CY - 22, CX + 22, CY + 22, fill="#0f172a", outline="#38bdf8", width=2)
        c.create_text(CX, CY, text="V2X", fill="#38bdf8", font=("Helvetica", 9, "bold"))

        # 4-way traffic signals & mini LCD boards
        sig_color = {"GREEN": "#22c55e", "YELLOW": "#eab308", "RED": "#ef4444"}
        for arm, sig in self.signals.items():
            sx, sy = SIGNAL_POS[arm]
            col = sig_color.get(sig.signal, "#ef4444")
            c.create_oval(sx - 14, sy - 14, sx + 14, sy + 14, fill=col, outline="#ffffff", width=2)
            c.create_text(sx, sy + 24, text=sig.lcd_text, fill="#e2e8f0", font=("Courier", 7, "bold"))

        # Draw ambulances with V2X wave pulse
        for amb in self.ambulances:
            if amb.arrived:
                continue
            x, y = amb.pos
            color = "#ef4444" if amb.criticality == "CRITICAL" else "#f59e0b"

            c.create_oval(
                x - self.wave_pulse, y - self.wave_pulse,
                x + self.wave_pulse, y + self.wave_pulse,
                outline=color, width=1.5
            )
            c.create_rectangle(x - 18, y - 12, x + 18, y + 12, fill="#ffffff", outline=color, width=2.5)
            c.create_rectangle(x - 5, y - 5, x + 5, y + 5, fill="#dc2626", outline="")
            c.create_text(x, y, text="+", fill="#ffffff", font=("Helvetica", 10, "bold"))

            tag = f"{amb.amb_id} ({amb.criticality[0]})"
            if not amb.cleared:
                tag += f" {amb.eta_sec:.1f}s"
            c.create_rectangle(x - 48, y - 31, x + 48, y - 16, fill="#0f172a", outline=color, width=1)
            c.create_text(x, y - 24, text=tag, fill="#ffffff", font=("Helvetica", 7, "bold"))

    def _schedule_tick(self) -> None:
        self.root.after(40, self._step)

    def _on_close(self) -> None:
        os.makedirs("logs", exist_ok=True)
        with open("logs/transipulse_4way_events.json", "w", encoding="utf-8") as f:
            json.dump(self.events, f, indent=2)
        with open("logs/transipulse_4way_events.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["time_sec", "event"])
            w.writeheader()
            w.writerows(self.events)
        self.root.destroy()


if __name__ == "__main__":
    ambs, cong = setup_simulation_inputs()
    root = tk.Tk()
    TransiPulse4WaySim(root, ambs, cong)
    root.mainloop()