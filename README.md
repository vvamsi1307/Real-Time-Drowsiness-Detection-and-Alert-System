# Real-Time Driver Drowsiness Detection and Alert System

A computer-vision **driver-safety system** that watches the driver's eyes through a webcam. When they stay closed too long, it escalates from a voice warning to hardware action (relay, SMS and a phone call) through an Arduino with a GSM module.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white) ![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white) ![dlib](https://img.shields.io/badge/dlib-68_landmarks-555?style=for-the-badge) ![Arduino](https://img.shields.io/badge/Arduino-GSM-00878F?style=for-the-badge&logo=arduino&logoColor=white)

## How it works

```mermaid
flowchart LR
  CAM[Webcam frame] --> FD[dlib face detector] --> LM[68-point landmarks]
  LM --> EAR[Eye Aspect Ratio]
  LM --> MAR[Mouth Aspect Ratio<br/>yawn check]
  EAR -->|EAR below 0.25, sustained| V[pyttsx3 voice alert]
  V --> S[Serial to Arduino]
  S --> R[RELAY: cut-off]
  S --> SMS[SMS with location]
  S --> CALL[Voice call]
```

- **Eye Aspect Ratio (EAR)** is computed from the six landmarks of each eye; `EYE_ASPECT_RATIO_THRESHOLD = 0.25`.
- **Mouth Aspect Ratio (MAR)** flags yawning; `MOUTH_ASPECT_RATIO_THRESHOLD = 0.5` (`cv.py`).
- **Escalation over serial (9600 baud).** The script sends `SMS:<number>:<msg>`, `CALL:<number>` and `RELAY` commands to the Arduino, which drives the GSM module and relay.
- **Location** is attached to the SMS. The current script uses an IP-geolocation lookup.
- **Auto-recovery.** The relay is re-enabled 10 s after the alert (`RELAY_REACTIVATION_TIME`).

## Scripts

| File | Purpose |
|---|---|
| `cv.py` | Standalone detector: EAR + MAR with voice alerts (no hardware needed) |
| `import time.py` | Full system: detector, serial link to Arduino, SMS/call/relay, location |
| `recognition.py`, `eye recogition.py` | Alert / relay handling variants |

## Run
```bash
pip install opencv-python dlib scipy pyttsx3 pyserial requests
# download shape_predictor_68_face_landmarks.dat (dlib model) next to the scripts
python cv.py            # vision + voice only
python "import time.py" # full system (set your COM port and phone number first)
```

---

<sub>Designed and built by <b>Veerapalli Vamsi</b> · Embedded Systems &amp; PCB Design · <a href="https://www.linkedin.com/in/veerapallivamsi">LinkedIn</a> · <a href="https://github.com/vvamsi1307">GitHub</a> · <a href="mailto:v.vamsi1307@gmail.com">Email</a></sub>
