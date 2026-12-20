import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import math

st.set_page_config(page_title="TENSIPULSE 2.0", layout="wide")

DIRECTIONS = ["North", "East", "South", "West"]
VECTORS = {
    "North": (0, 1), "East": (1, 0),
    "South": (0, -1), "West": (-1, 0)
}
ROAD_WIDTH = 2.6
EDGE = 5.0
APPROACH_SCALE_M = 900.0
CROSSING_DISTANCE_M = 30.0
SEVERITY_LABELS = {1: "Low", 2: "Moderate", 3: "High", 4: "Very high", 5: "Critical"}

st.title("TENSIPULSE 2.0")
st.subheader("Ambulance-Triggered Intelligent Traffic Clearance")
st.info("Interactive single-junction software simulation. This prototype is not connected to real traffic signals.")

# -------------------- Scenario configuration --------------------
st.sidebar.header("1. Junction road layout")
roads = st.sidebar.multiselect(
    "Connected roads", DIRECTIONS, default=DIRECTIONS,
    help="Only selected roads are drawn and can be used by ambulances."
)
if len(roads) < 2:
    st.error("Select at least two connected roads.")
    st.stop()

st.sidebar.header("2. Hospital")
hospital = st.sidebar.selectbox(
    "Hospital is located towards", roads,
    index=roads.index("East") if "East" in roads else 0
)

st.sidebar.header("3. Ambulance scenarios")
num_ambulances = st.sidebar.selectbox("Number of ambulances", [1, 2, 3], index=0)

scenario_inputs = []
for i in range(num_ambulances):
    with st.sidebar.expander(f"Ambulance A{i+1}", expanded=(i == 0)):
        entry_options = [d for d in roads if d != hospital]
        if not entry_options:
            st.error("Each ambulance needs a different connected entry and hospital exit.")
            st.stop()
        default_entry = entry_options[i % len(entry_options)]
        entry = st.selectbox(
            f"A{i+1} entry direction", entry_options,
            index=entry_options.index(default_entry), key=f"entry_{i}"
        )
        start_distance = st.slider(
            f"A{i+1} starting distance (m)", 100, 1000, 500 if i == 0 else 650,
            25, key=f"distance_{i}"
        )
        speed = st.slider(
            f"A{i+1} speed (km/h)", 20, 80, 60, 5, key=f"speed_{i}"
        )
        severity = st.select_slider(
            f"A{i+1} emergency severity", options=[1, 2, 3, 4, 5],
            value=[4, 3, 5][i], format_func=lambda x: f"{x} - {SEVERITY_LABELS[x]}",
            key=f"severity_{i}"
        )
        congestion = st.slider(
            f"A{i+1} road congestion (%)", 0, 100, [40, 75, 20][i],
            5, key=f"congestion_{i}"
        )
        scenario_inputs.append({
            "id": f"A{i+1}", "entry": entry, "exit": hospital,
            "distance": float(start_distance), "speed": float(speed),
            "severity": int(severity), "congestion": int(congestion)
        })

st.sidebar.header("4. Signal timings")
trigger_distance = st.sidebar.slider("Clearance trigger distance (m)", 50, 400, 250, 25)
amber_duration = st.sidebar.slider("Amber interval (s)", 1, 6, 3)
all_red_duration = st.sidebar.slider("All-red interval (s)", 1, 5, 2)
restore_duration = st.sidebar.slider("Restoration interval (s)", 1, 5, 2)

# -------------------- Priority calculation --------------------
def eta_seconds(ambulance):
    return ambulance["distance"] / max(ambulance["speed"] / 3.6, 0.1)

def priority_order(ambulances):
    # Severity is the primary criterion. For equal severity, lower ETA wins;
    # if ETA is also equal, higher congestion receives priority.
    pending = [a for a in ambulances if a["status"] not in ("Passed", "Crossing")]
    return sorted(
        pending,
        key=lambda a: (-a["severity"], eta_seconds(a), -a["congestion"], a["id"])
    )

def reset_simulation():
    st.session_state.ambulances = [
        {**a, "status": "Approaching", "cross_progress": 0.0}
        for a in scenario_inputs
    ]
    st.session_state.sim_state = "Approaching"
    st.session_state.elapsed_s = 0
    st.session_state.stage_s = 0
    st.session_state.active_id = None
    st.session_state.completed_ids = []
    st.session_state.run_roads = list(roads)
    st.session_state.run_hospital = hospital
    st.session_state.run_trigger = trigger_distance
    st.session_state.run_amber = amber_duration
    st.session_state.run_all_red = all_red_duration
    st.session_state.run_restore = restore_duration
    st.session_state.priority_log = []

if "sim_state" not in st.session_state:
    reset_simulation()

# -------------------- Simulation engine --------------------
def get_ambulance(ambulance_id):
    return next(a for a in st.session_state.ambulances if a["id"] == ambulance_id)

def choose_next_ambulance():
    candidates = [
        a for a in st.session_state.ambulances
        if a["status"] not in ("Passed", "Crossing")
    ]
    if not candidates:
        st.session_state.active_id = None
        st.session_state.sim_state = "Restoring signals"
        st.session_state.stage_s = 0
        return
    selected = priority_order(candidates)[0]
    st.session_state.active_id = selected["id"]
    selected["status"] = "Selected"
    st.session_state.priority_log.append(
        f'{selected["id"]} selected (severity {selected["severity"]}/5, '
        f'ETA {eta_seconds(selected):.1f}s, congestion {selected["congestion"]}%).'
    )
    st.session_state.sim_state = "Ambulance movement"
    st.session_state.stage_s = 0

def simulation_tick():
    state = st.session_state.sim_state
    st.session_state.elapsed_s += 1
    st.session_state.stage_s += 1

    if state == "Approaching":
        for a in st.session_state.ambulances:
            if a["status"] == "Approaching":
                a["distance"] = max(0.0, a["distance"] - a["speed"] / 3.6)
        if any(a["distance"] <= st.session_state.run_trigger for a in st.session_state.ambulances
               if a["status"] == "Approaching"):
            st.session_state.sim_state = "Amber clearance"
            st.session_state.stage_s = 0

    elif state == "Amber clearance":
        # All approaching ambulances continue towards the stop line during amber.
        for a in st.session_state.ambulances:
            if a["status"] in ("Approaching", "Waiting"):
                a["distance"] = max(0.0, a["distance"] - a["speed"] / 3.6)
                if a["distance"] <= 0:
                    a["status"] = "Waiting"
        if st.session_state.stage_s >= st.session_state.run_amber:
            st.session_state.sim_state = "All-red clearance"
            st.session_state.stage_s = 0

    elif state == "All-red clearance":
        # Continue approach during all-red; ambulances reaching the stop line wait.
        for a in st.session_state.ambulances:
            if a["status"] in ("Approaching", "Waiting"):
                a["distance"] = max(0.0, a["distance"] - a["speed"] / 3.6)
                if a["distance"] <= 0:
                    a["status"] = "Waiting"
        if st.session_state.stage_s >= st.session_state.run_all_red:
            choose_next_ambulance()

    elif state == "Ambulance movement":
        active = get_ambulance(st.session_state.active_id)
        active["status"] = "Crossing"
        if active["distance"] > 0:
            active["distance"] = max(0.0, active["distance"] - active["speed"] / 3.6)
        else:
            active["cross_progress"] += (active["speed"] / 3.6) / CROSSING_DISTANCE_M
            if active["cross_progress"] >= 1.0:
                active["cross_progress"] = 1.0
                active["status"] = "Passed"
                st.session_state.completed_ids.append(active["id"])
                st.session_state.active_id = None
                remaining = [
                    a for a in st.session_state.ambulances
                    if a["status"] not in ("Passed",)
                ]
                if remaining:
                    st.session_state.sim_state = "Amber clearance"
                    st.session_state.stage_s = 0
                else:
                    st.session_state.sim_state = "Restoring signals"
                    st.session_state.stage_s = 0

    elif state == "Restoring signals":
        if st.session_state.stage_s >= st.session_state.run_restore:
            st.session_state.sim_state = "Finished"
            st.session_state.stage_s = 0

def advance(seconds=1):
    for _ in range(seconds):
        if st.session_state.sim_state in ("Ready", "Finished"):
            break
        simulation_tick()

# -------------------- Controls --------------------
c1, c2, c3, c4 = st.columns(4)
with c1:
    if st.button("Start / Apply Scenario", use_container_width=True):
        reset_simulation()
        st.session_state.sim_state = "Approaching"
        st.rerun()
with c2:
    if st.button("Advance 1 Second", use_container_width=True,
                 disabled=st.session_state.sim_state in ("Ready", "Finished")):
        advance(1)
        st.rerun()
with c3:
    if st.button("Advance 10 Seconds", use_container_width=True,
                 disabled=st.session_state.sim_state in ("Ready", "Finished")):
        advance(10)
        st.rerun()
with c4:
    if st.button("Reset", use_container_width=True):
        reset_simulation()
        st.rerun()

state = st.session_state.sim_state

# -------------------- Signal movement selection --------------------
STRAIGHT_HEAD = {"North": "South", "South": "North", "East": "West", "West": "East"}
TURN_HEAD = {
    ("North", "East"): "North", ("North", "West"): "West",
    ("East", "North"): "North", ("East", "South"): "East",
    ("South", "East"): "East", ("South", "West"): "South",
    ("West", "North"): "West", ("West", "South"): "South",
}
def signal_for_movement(entry, exit_direction):
    if (entry, exit_direction) in [
        ("North", "South"), ("South", "North"),
        ("East", "West"), ("West", "East")
    ]:
        return STRAIGHT_HEAD[entry]
    return TURN_HEAD[(entry, exit_direction)]

signals = {d: "RED" for d in DIRECTIONS}
normal_green = [d for d in ("North", "South") if d in st.session_state.run_roads]
if not normal_green:
    normal_green = [d for d in ("East", "West") if d in st.session_state.run_roads]

if state in ("Ready", "Approaching", "Finished"):
    for d in normal_green:
        signals[d] = "GREEN"
elif state == "Amber clearance":
    for d in normal_green:
        signals[d] = "AMBER"
elif state == "Ambulance movement" and st.session_state.active_id:
    active = get_ambulance(st.session_state.active_id)
    signals[signal_for_movement(active["entry"], active["exit"])] = "GREEN"
# All-red and restoration remain red in this simplified prototype.

# -------------------- Map drawing --------------------
def bezier(p0, p1, p2, t):
    return (
        (1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t**2*p2[0],
        (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t**2*p2[1]
    )

def ambulance_position(a):
    vx, vy = VECTORS[a["entry"]]
    ox, oy = VECTORS[a["exit"]]
    # Even after priority green is granted, the ambulance stays on its
    # approach road until its displayed distance reaches zero.
    if a["status"] != "Passed" and (a["status"] != "Crossing" or a["distance"] > 0):
        offset = 1.8 + (min(a["distance"], APPROACH_SCALE_M) / APPROACH_SCALE_M) * 2.8
        return (vx * offset, vy * offset)
    if a["status"] == "Passed":
        return (ox * 4.4, oy * 4.4)
    return bezier((vx*1.8, vy*1.8), (0, 0), (ox*4.4, oy*4.4), a["cross_progress"])

def draw_map():
    fig, ax = plt.subplots(figsize=(8, 7))
    ax.set_xlim(-5.5, 5.5)
    ax.set_ylim(-5.5, 5.5)
    ax.set_aspect("equal")
    ax.set_facecolor("#dfe6df")
    for d in st.session_state.run_roads:
        vx, vy = VECTORS[d]
        if vx == 0:
            y0 = 0 if vy > 0 else -EDGE
            ax.add_patch(Rectangle((-ROAD_WIDTH/2, y0), ROAD_WIDTH, EDGE,
                                   facecolor="#454545", zorder=1))
            ax.plot([0, 0], [1.5*vy, 4.8*vy], color="white",
                    linestyle=(0, (5, 5)), linewidth=1.5, zorder=2)
            ax.plot([-1.2, 1.2], [1.5*vy, 1.5*vy], color="white", linewidth=3, zorder=3)
        else:
            x0 = 0 if vx > 0 else -EDGE
            ax.add_patch(Rectangle((x0, -ROAD_WIDTH/2), EDGE, ROAD_WIDTH,
                                   facecolor="#454545", zorder=1))
            ax.plot([1.5*vx, 4.8*vx], [0, 0], color="white",
                    linestyle=(0, (5, 5)), linewidth=1.5, zorder=2)
            ax.plot([1.5*vx, 1.5*vx], [-1.2, 1.2], color="white", linewidth=3, zorder=3)

    lamps = {"North": (1.85, 2.35), "East": (2.35, -1.85),
             "South": (-1.85, -2.35), "West": (-2.35, 1.85)}
    cars = {"North": (0.55, 2.05), "East": (2.05, 0.55),
            "South": (-0.55, -2.05), "West": (-2.05, -0.55)}
    for d in st.session_state.run_roads:
        vx, vy = VECTORS[d]
        ax.text(4.45*vx, 4.45*vy, d.upper(), ha="center", va="center",
                fontsize=9, weight="bold", zorder=5)
        sx, sy = lamps[d]
        colour = {"RED": "#e31b23", "AMBER": "#ffb000", "GREEN": "#20a44b"}[signals[d]]
        ax.add_patch(Circle((sx, sy), 0.22, color=colour, ec="white", linewidth=1.2, zorder=7))
        ax.text(sx, sy+0.42, signals[d], ha="center", fontsize=7, weight="bold", zorder=8)
        faces = {"North": "South", "South": "North", "East": "West", "West": "East"}[d]
        ax.text(sx, sy+0.68, f"faces {faces}", ha="center", fontsize=5.5, zorder=8)
        if signals[d] != "GREEN":
            cx, cy = cars[d]
            ax.scatter(cx, cy, marker="s", s=170, color="#f4c542",
                       edgecolors="black", zorder=6)
            ax.text(cx, cy, "CAR", ha="center", va="center", fontsize=6, weight="bold", zorder=7)

    hx, hy = VECTORS[st.session_state.run_hospital]
    ax.scatter(4.0*hx, 4.0*hy, marker="*", s=520, color="#28a745", edgecolors="white", zorder=8)
    ax.text(4.0*hx, 4.0*hy-(0.48 if hy >= 0 else -0.48),
            "HOSPITAL", ha="center", fontsize=8, weight="bold", zorder=9)

    for a in st.session_state.ambulances:
        if a["status"] == "Passed":
            continue
        x, y = ambulance_position(a)
        ax.scatter(x, y, marker="s", s=390, color="#e53935",
                   edgecolors="white", linewidths=2, zorder=10)
        ax.text(x, y, a["id"], ha="center", va="center",
                fontsize=7, color="white", weight="bold", zorder=11)

    ax.set_title(f"Junction | Stage: {state}", fontsize=12, weight="bold")
    ax.axis("off")
    fig.tight_layout()
    return fig

# -------------------- Dashboard --------------------
left, right = st.columns([1.25, 1])
with left:
    st.subheader("Junction Simulation")
    fig = draw_map()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

with right:
    st.subheader("Emergency Alert LCD")
    if state == "Ready":
        lcd = "SYSTEM READY\nWaiting for ambulance request..."
    elif state in ("Approaching", "Amber clearance", "All-red clearance"):
        approaching = [a for a in st.session_state.ambulances if a["status"] in ("Approaching", "Waiting")]
        if approaching:
            nearest = min(approaching, key=lambda a: a["distance"])
            lcd = (f"{nearest['id']} APPROACHING\nPLEASE GIVE WAY\n"
                   f"ROUTE: {nearest['entry'].upper()} → {nearest['exit'].upper()}\n"
                   f"DISTANCE: {nearest['distance']:.0f} m\n{state.upper()}")
        else:
            lcd = f"{state.upper()}\nPREPARING PRIORITY MOVEMENT"
    elif state == "Ambulance movement":
        active = get_ambulance(st.session_state.active_id)
        if active["distance"] > 0:
            lcd = (f"{active['id']} PRIORITY GREEN\nAPPROACHING STOP LINE\n"
                   f"DISTANCE: {active['distance']:.0f} m\n"
                   f"ROUTE: {active['entry'].upper()} → {active['exit'].upper()}")
        else:
            lcd = (f"{active['id']} PRIORITY MOVEMENT\nCROSSING JUNCTION\n"
                   f"ROUTE: {active['entry'].upper()} → {active['exit'].upper()}")
    elif state == "Restoring signals":
        lcd = "ALL AMBULANCES PASSED\nRESTORING NORMAL TRAFFIC..."
    else:
        lcd = "JUNCTION RESTORED\nNORMAL TRAFFIC MAY PROCEED"
    st.code(lcd, language=None)

    st.metric("Simulation time", f"{st.session_state.elapsed_s} s")
    st.metric("Controller stage", state)
    if state == "Ambulance movement" and st.session_state.active_id:
        active = get_ambulance(st.session_state.active_id)
        distance_display = f"{active['distance']:.0f} m" if active["distance"] > 0 else "Crossing"
    else:
        pending = [a for a in st.session_state.ambulances if a["status"] in ("Approaching", "Waiting")]
        distance_display = f"{min((a['distance'] for a in pending), default=0):.0f} m" if pending else "—"
    st.metric("Distance to junction", distance_display)

st.divider()

# -------------------- Priority dashboard --------------------
st.subheader("Ambulance Status & Adaptive Priority")
ordered = priority_order(st.session_state.ambulances)
if ordered:
    st.caption("Priority rule: higher severity first; for equal severity, lower ETA first; if ETA is equal, higher congestion first.")
    rows = []
    for rank, a in enumerate(ordered, start=1):
        rows.append({
            "Priority": rank,
            "Ambulance": a["id"],
            "Route": f'{a["entry"]} → {a["exit"]}',
            "Severity": f'{a["severity"]}/5 ({SEVERITY_LABELS[a["severity"]]})',
            "ETA to junction": f'{eta_seconds(a):.1f} s',
            "Congestion": f'{a["congestion"]}%',
            "Distance": f'{a["distance"]:.0f} m',
            "Status": a["status"]
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
else:
    st.success("All configured ambulances have passed the junction.")

if st.session_state.priority_log:
    st.subheader("Controller Decision Log")
    for item in st.session_state.priority_log:
        st.write("• " + item)

st.subheader("Traffic Signal States")
for d in st.session_state.run_roads:
    st.write(f"**{d}-side signal** (faces { {'North':'South','South':'North','East':'West','West':'East'}[d] } approach): {signals[d]}")

st.subheader("Test checklist")
st.markdown("""
- Test every entry direction and each available destination direction.
- Test straight, left-turn and right-turn movements and verify the selected green signal.
- Test 1, 2 and 3 ambulances, including equal-severity and different-severity cases.
- Check that severity dominates ETA; for equal severity, lower ETA wins; congestion breaks an ETA tie.
- Check distance updates during approach, amber and all-red; verify an ambulance waits at the stop line if it arrives early.
- Check that only one ambulance crosses at a time and that the controller clears signals before the next ambulance.
- Check that normal traffic is restored only after all ambulances pass.
""")
st.caption("Prototype assumptions: ETA is estimated from current distance and configured speed; congestion is a tie-breaker after severity and ETA. Signal-head placement is an illustrative model and requires real junction geometry and engineering validation before any real-world use.")
