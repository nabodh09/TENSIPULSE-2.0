# Automatic-Simulation

## Overview
The Automatic-Simulation version of TENSIPULSE 2.0 is a real-time animated traffic intersection simulator developed using Python and Tkinter.

It demonstrates how an ambulance-responsive traffic coordination system can estimate ambulance arrival times, select priorities and automatically manage simulated traffic signal transitions.

## Features
- Animated four-way intersection.
- Supports 1–4 ambulances.
- Configurable ambulance approach direction.
- Adjustable ambulance speed and congestion.
- Emergency criticality levels.
- ETA calculation.
- Multiple-ambulance priority arbitration.
- Automatic Yellow/Amber → All-Red → Green transitions.
- Live ambulance movement and signal updates.
- Event logging in CSV and JSON formats.

## Technologies Used
- Python
- Tkinter

## Installation and Setup

### 1. Install Python
Install Python 3 on your system.

### 2. Run the Application

Open a terminal inside the Automatic-Simulation folder and execute:

```bash
python app.py
```

Tkinter is included with many standard Python installations.

## How to Use
1. Run the application.
2. Select a predefined scenario or enter ambulance details through the console.
3. Configure the number of ambulances, approach directions, criticality, speed and congestion.
4. Observe the animated ambulance movement and automatic signal transitions.
5. Review the ETA panel and event log.
6. Close the application to save the event logs.

## Simulation Scope
This version demonstrates automatic ambulance-priority coordination at a single four-way intersection. Ambulances are modelled with straight-through movement.

The simulation is intended for demonstration and testing. It does not connect to or control actual public-road traffic signals.

---

**TENSIPULSE 2.0 | Automatic-Simulation Version**
