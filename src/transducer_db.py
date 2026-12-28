import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional


class ScheduleTransducerDB:
    """Transducer agent/layer isolating SQLite queries from simulation agents."""

    def __init__(self, db_path: str = "data/cinema_schedules.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    city TEXT NOT NULL,
                    cinema_name TEXT NOT NULL,
                    hall_tier TEXT NOT NULL,
                    movie_title TEXT NOT NULL,
                    genre TEXT NOT NULL,
                    showtime TEXT NOT NULL,
                    price_lkr INTEGER NOT NULL,
                    rows INTEGER NOT NULL,
                    cols INTEGER NOT NULL
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) AS c FROM schedules").fetchone()["c"]
            if count == 0:
                seed_rows = [
                    ("Dehiwala", "Liberty Lite", "Standard", "Stellar Horizon", "Sci-Fi", "18:30", 1400, 10, 10),
                    ("Mount Lavinia", "Marine Cineplex", "VIP", "Stellar Horizon", "Sci-Fi", "19:15", 2600, 10, 10),
                    ("Colombo", "Regal Grand", "IMAX", "Echoes of Lanka", "Thriller", "20:00", 3200, 10, 10),
                    ("Ratmalana", "Airport Rd Cinema", "Standard", "Midnight Harbor", "Drama", "17:45", 1200, 10, 10),
                ]
                conn.executemany(
                    """
                    INSERT INTO schedules (
                        city, cinema_name, hall_tier, movie_title, genre, showtime, price_lkr, rows, cols
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    seed_rows,
                )
            conn.commit()

    def query_schedules(
        self,
        city: Optional[str] = None,
        genre: Optional[str] = None,
        max_price_lkr: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM schedules WHERE 1=1"
        params: List[Any] = []
        if city:
            sql += " AND LOWER(city) = LOWER(?)"
            params.append(city)
        if genre:
            sql += " AND LOWER(genre) = LOWER(?)"
            params.append(genre)
        if max_price_lkr is not None:
            sql += " AND price_lkr <= ?"
            params.append(max_price_lkr)
        sql += " ORDER BY price_lkr ASC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
