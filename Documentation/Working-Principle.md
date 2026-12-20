# TENSIPULSE 2.0 – Working Principle

## 1. Ambulance Detection
The proposed ambulance unit sends an emergency alert containing information such as its direction and urgency to the approaching junction.

## 2. ETA Estimation
The junction controller estimates how long the ambulance may take to reach the intersection using its distance, speed and traffic conditions.

## 3. Priority Evaluation
The system evaluates approaching ambulances based on their criticality, estimated arrival time and congestion conditions.

## 4. Signal Coordination
The software simulation demonstrates the signal transition process:

- Amber phase
- All-red clearance phase
- Priority green phase
- Restoration of normal traffic signals

## 5. Driver Alert
A proposed LCD display provides a warning about an approaching ambulance and requests nearby drivers to give way.

## 6. Multiple Ambulances
When multiple ambulances approach the junction, the priority mechanism evaluates them and selects an ambulance for priority passage.

## 7. Return to Normal Operation
After the priority movement is completed, the simulation restores the normal traffic signal operation.

## 8. Implementation Scope
The project currently demonstrates these concepts through two software simulations: a manual-control Streamlit application and an automatic Tkinter application. The proposed ESP32-based hardware system has not yet been physically integrated.
