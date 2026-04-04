# AerialGuard v2

Real-time aerial security platform with YOLOv8 tracking, lightweight threat scoring, incident lifecycle management, SQLite persistence, and a 4-page SOC dashboard.

## What changed vs reference
- **Zones removed fully** from detection loop, alerts, tactical rendering, and UI logic.
- Removed the **flight analytics** pipeline, API routes, and dashboard page to reduce CPU, memory, and browser load.
- Added lighter detection-driven alerts and performance throttles for inference, JPEG streaming, and UI refresh.
- Kept incident clips/thumbnails and the main operational API surface.

## Run
```bash
pip install -r requirements.txt
python -m src.main --no-gui
```
Open `http://localhost:5000`.
