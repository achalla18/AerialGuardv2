# AerialGuard v2 (Zone-less Enhanced)

Real-time aerial security platform with YOLOv8 tracking, behavior analytics, layered threat scoring, incident lifecycle management, SQLite persistence, and a 5-page SOC dashboard.

## What changed vs reference
- **Zones removed fully** from detection loop, alerts, tactical rendering, and UI logic.
- Added **rapid-approach alerting** and cleaner fallback behavior when YOLO isn't available.
- Kept incident clips/thumbnails and full API suite (zones route now returns disabled).

## Run
```bash
pip install -r requirements.txt
python -m src.main --no-gui
```
Open `http://localhost:5000`.
