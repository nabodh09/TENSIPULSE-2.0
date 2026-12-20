# TENSIPULSE 2.0
### Ambulance-Responsive Traffic Signal Coordination System

**An intelligent traffic coordination concept exploring how emergency vehicles can receive priority at busy intersections.**

## 🚨 Problem Statement

Ambulances can experience delays at congested intersections due to traffic density and conventional signal operation. Even a short delay can affect emergency response.

## 💡 Our Solution

TENSIPULSE 2.0 explores an ambulance-responsive traffic coordination system that uses early emergency alerts, arrival-time estimation and priority selection to prepare intersections for emergency vehicles.

## ⚙️ Working Principle

1. **Detection:** An ambulance sends an emergency-priority alert to the approaching junction.
2. **ETA Estimation:** The system estimates arrival time using ambulance speed, distance and congestion.
3. **Priority Selection:** Ambulances are evaluated using emergency criticality, ETA and congestion-related factors.
4. **Signal Coordination:** The simulation demonstrates traffic signal transitions to provide priority to the selected ambulance.
5. **Driver Notification:** A proposed LCD display can alert nearby drivers.
6. **Restoration:** Normal traffic operation resumes after the priority movement.

## 🖥️ Software Implementations

### 1. Manual-Control Simulation
A Streamlit and Matplotlib-based simulation that allows users to configure ambulance scenarios and manually advance the simulation.

[View Manual-Control](Manual-Control/)

### 2. Automatic-Simulation
A Python Tkinter-based animated simulation featuring live ambulance movement, ETA calculation, priority arbitration and automatic signal transitions.

[View Automatic-Simulation](Automatic-Simulation/)

## 🛠️ Proposed Hardware

- ESP32-based junction controller
- Ambulance-mounted wireless transmitter
- Junction-side wireless receiver
- LCD alert display

*The current implementation consists of software simulations. Physical hardware integration is proposed future work.*

## 🔮 Future Scope

- ESP32 hardware development and integration.
- Wireless communication testing.
- Multi-intersection coordination.
- Further refinement and validation of the priority algorithm.
- Evaluation with relevant traffic authorities.

## ⚠️ Limitations

- Both simulations currently represent a single four-way intersection.
- The automatic version models straight-through ambulance movement.
- The simulations are not validated for real-world traffic deployment.
- No actual public-road traffic signals are controlled.

## 📁 Repository Structure

```text
TENSIPULSE-2.0/
│
├── Manual-Control/
│   ├── app.py
│   ├── README.md
│   └── requirements.txt
│
├── Automatic-Simulation/
│   ├── app.py
│   └── README.md
│
├── DEMO VIDEO/
│   ├── Automatic Simulation Demo Video
│   ├── Manual Simulation Demo Video
│   └── Demo Video Instruction
│
├── Documentation/
│   ├── System-Architecture.md
│   ├── Working-Principle.md
│   ├── Priority-Algorithm.md
│   └── Limitations-and-Future-Scope.md
│
├── architecture diagram.jpeg
│
├── TENSIPULSE IDEA SUBMISSION.pdf
├── README.md
└── .gitignore
```

---

**TENSIPULSE 2.0 — Exploring Smarter Traffic Coordination for Emergency Response.**
