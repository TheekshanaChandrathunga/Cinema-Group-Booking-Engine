# Explanation Booklet — Draft Pages (Pre-Mesa-3.x Upgrade)

## Page 1: Cover & Video Demo
- **Title:** Multi-Agent Cinema Group-Booking Engine (Practical Booklet)
- **Video Demonstration Link:** `[PASTE UNLISTED YOUTUBE / DRIVE LINK HERE]`
- **Baseline Reference:** `p2.Cinema_Seats_Booking.ipynb` (Mesa 2.3.2)

## Page 2: L2/L3 Methodology & Ontology Mapping
- **Transducer DB (`src/transducer_db.py`):** Decouples SQLite queries from agents.
- **Yellow Pages (`src/yellow_pages.py`):** Registers `cinema-schedules` providers by `city`.
- **Ontology (`src/ontology.py`):** `Address`, `Cinema`, `Movie`, `IsScheduled`, `LocatePhone`.

## Page 3: Baseline Bug & Screenshot Evidence
- Paste screenshot of `p2.Cinema_Seats_Booking.ipynb` showing duplicate seat claims.
- Explain why `get_cell_list_contents` without atomic state tracking allows collisions.

## Page 4: Coordinated Upgrade, Tests & Heatmap
- Paste screenshot of `pytest -q` output.
- Paste screenshot of `python -m src.benchmark` output and `outputs/seat_occupancy_heatmap.png`.
- Embed `outputs/benchmark_summary.csv` comparison table.
