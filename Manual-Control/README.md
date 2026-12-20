# Manual-Control Simulation

## Overview
The Manual-Control version of TENSIPULSE 2.0 is a Python-based simulation developed using Streamlit and Matplotlib.

It allows users to configure ambulance scenarios and manually advance the simulation to observe how the traffic signal system responds.

## Features
- Four-way junction simulation.
- Supports multiple ambulances (1–3).
- Configurable ambulance entry direction.
- Adjustable distance and speed.
- Emergency severity selection.
- Traffic congestion configuration.
- Manual simulation progression.
- Visual representation of ambulance movement and traffic signals.
- Priority dashboard and decision log.

## Technologies Used
- Python
- Streamlit
- Matplotlib

## Installation and Setup

### 1. Install Python
Install Python 3 on your system.

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Environment

**Windows:**
```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install streamlit matplotlib
```

## Running the Application

Navigate to the Manual-Control folder and execute:

```bash
streamlit run app.py
```

The simulation will open in your web browser.

## How to Use
1. Configure the junction and hospital direction.
2. Select the number of ambulances.
3. Enter ambulance details such as direction, distance, speed, severity and congestion.
4. Start the simulation.
5. Advance the simulation manually to observe signal changes and ambulance movement.

## Simulation Scope
This version demonstrates ambulance-priority traffic coordination through manually controlled simulation steps. It is intended for demonstration and testing of the proposed concept, not for controlling real traffic signals.

---

**TENSIPULSE 2.0 | Manual-Control Version**
