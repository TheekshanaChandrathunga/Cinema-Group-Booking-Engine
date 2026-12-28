# Multi-Agent Cinema Group-Booking Engine (Mesa 2.3.2 Compatible)

Standalone upgrade of `p2.Cinema_Seats_Booking.ipynb` without upgrading Mesa to 3.x.

## Upgrades Included (Pre-Mesa-3.x)
1. **Atomic Seat State Machine & Locking**: Replaces check-then-print logic with `AVAILABLE`, `HELD` (with TTL), and `BOOKED` states plus `grid.move_agent` / occupancy tracking so double-bookings cannot occur.
2. **Database Transducer Layer (`src/transducer_db.py`)**: Isolates SQLite schedule queries behind a transducer interface (matching L2/L3 Transducer approach).
3. **Yellow Pages Registry (`src/yellow_pages.py`)**: Directory Facilitator-style service registration and city/branch lookup (matching L2/L3 Discovery).
4. **Group Preference & Contiguous Seat Allocation (`src/agents.py`, `src/model.py`)**: Weighted scoring for showtime, genre, hall tier, budget, and adjacent seats, plus TTL hold expiration.
5. **Side-by-Side Benchmarking & Visualization (`src/benchmark.py`)**: Compares baseline random booking (1-step & 20-step) against coordinated group booking and exports heatmaps + CSV metrics.
