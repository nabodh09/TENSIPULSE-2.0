# TENSIPULSE 2.0 – Priority Algorithm

## 1. Purpose
The priority algorithm determines which approaching ambulance should receive priority at the intersection.

## 2. Parameters Considered
The simulations consider:
- **Criticality:** The urgency level of the emergency.
- **ETA:** Estimated time required to reach the junction.
- **Congestion:** Traffic conditions on the approaching road.

## 3. Manual-Control Simulation
The manual version follows a severity-first approach:
1. Ambulances with higher severity receive higher priority.
2. If severity is equal, the ambulance with the lower ETA is preferred.
3. If both severity and ETA are equal, congestion is used as a tie-breaker.

## 4. Automatic Simulation
The automatic version uses a weighted priority evaluation involving:
- Emergency criticality.
- Estimated arrival time.
- Waiting time.
- Congestion conditions.

A critical ambulance generally receives preference, but a significantly closer ambulance may receive priority depending on the ETA difference and maximum critical-priority hold time.

## 5. Important Note
The two simulations use different priority implementations. The algorithm is currently demonstrated in software and may require further refinement and testing before any real-world application.
