# TENSIPULSE 2.0 – System Architecture

## 1. Introduction

TENSIPULSE 2.0 explores an ambulance-responsive traffic coordination system that aims to reduce delays faced by emergency vehicles at busy intersections.

The proposed architecture consists of an ambulance unit, a junction control unit and a driver information display.

## 2. Main Components

### Ambulance Unit
- Sends an emergency-priority alert.
- Shares ambulance-related information such as direction and urgency.
- Enables early notification of an approaching junction.

### Junction Control Unit
- Proposed ESP32-based controller.
- Receives ambulance alerts through a wireless communication unit.
- Estimates ambulance arrival time.
- Evaluates emergency priority.
- Coordinates the proposed traffic signal sequence.

### Driver Information Display
- Proposed LCD display.
- Shows an approaching-ambulance warning.
- Requests nearby drivers to give way.

## 3. Software Architecture

The concept is demonstrated through two independent software implementations:

**Manual-Control Simulation**
- Python
- Streamlit
- Matplotlib

**Automatic Simulation**
- Python
- Tkinter
- Automatic ambulance animation and signal-state transitions.

## 4. System Status

The two software simulations are implemented. The ESP32 controller, ambulance transmitter, wireless receiver and LCD are proposed hardware components that have not yet been physically integrated.

## 5. Architecture Diagram

Refer to the Proposed System Architecture diagram in the project idea file.

---

**TENSIPULSE 2.0 | System Architecture**
