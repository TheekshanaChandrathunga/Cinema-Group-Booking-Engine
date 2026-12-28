import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from mesa import Agent, Model
from mesa.time import RandomActivation
from mesa.space import MultiGrid

from src.model import CoordinatedCinemaModel


class BaselineCustomerAgent(Agent):
    """Faithful reproduction of p2.Cinema_Seats_Booking.ipynb (contains double-booking bug)."""

    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)
        self.booking = 0
        self.chosen_seat = None

    def step(self):
        x = self.random.randrange(self.model.grid.width)
        y = self.random.randrange(self.model.grid.height)
        cell_content = self.model.grid.get_cell_list_contents([(x, y)])
        if len(cell_content) == 0:
            self.booking = 1
            self.chosen_seat = (x, y)
        else:
            self.booking = 0


class BaselineCinemaModel(Model):
    def __init__(self, N=15, width=10, height=10, seed=42):
        super().__init__(seed=seed)
        self.num_agents = N
        self.grid = MultiGrid(width, height, True)
        self.schedule = RandomActivation(self)
        for i in range(self.num_agents):
            a = BaselineCustomerAgent(i, self)
            x = self.random.randrange(self.grid.width)
            y = self.random.randrange(self.grid.height)
            self.grid.place_agent(a, (x, y))
            self.schedule.add(a)

    def step(self):
        self.schedule.step()


def run_benchmark(out_dir: str = "outputs"):
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # Baseline 1-step run
    base = BaselineCinemaModel(N=15, width=10, height=10, seed=42)
    base.step()
    seat_claims = {}
    for ag in base.schedule.agents:
        if ag.booking == 1 and ag.chosen_seat is not None:
            seat_claims.setdefault(ag.chosen_seat, []).append(ag.unique_id)
    base_duplicates = sum(1 for owners in seat_claims.values() if len(owners) > 1)
    base_booked_claims = sum(1 for ag in base.schedule.agents if ag.booking == 1)

    # Coordinated run
    coord = CoordinatedCinemaModel(width=10, height=10, num_groups=4, group_size=3, city="Dehiwala", seed=42)
    for _ in range(5):
        coord.step()
    coord_booked = sum(1 for s in coord.seat_state.values() if s["state"] == "BOOKED")
    coord_duplicates = sum(1 for coord_xy in coord.seat_state if len(coord.grid.get_cell_list_contents([coord_xy])) > 1)

    metrics = [
        {"metric": "Booked_Claims_or_Seats", "baseline_1step": base_booked_claims, "coordinated_5step": coord_booked},
        {"metric": "Duplicate_Seat_Bookings", "baseline_1step": base_duplicates, "coordinated_5step": coord_duplicates},
        {"metric": "Confirmed_Groups", "baseline_1step": 0, "coordinated_5step": sum(1 for o in coord.organizers if o.confirmed)},
    ]

    with open(out_path / "benchmark_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "baseline_1step", "coordinated_5step"])
        writer.writeheader()
        writer.writerows(metrics)

    # Heatmap of coordinated seat occupancy
    grid_img = np.zeros((coord.height, coord.width))
    for (x, y), info in coord.seat_state.items():
        if info["state"] == "BOOKED":
            grid_img[y, x] = 1.0
        elif info["state"] == "HELD":
            grid_img[y, x] = 0.5

    plt.figure(figsize=(6, 5))
    plt.imshow(grid_img, origin="lower", cmap="YlGnBu", vmin=0, vmax=1)
    plt.title("Coordinated Cinema Hall Occupancy (0=Free, 1=Booked)")
    plt.xlabel("Seat Column (X)")
    plt.ylabel("Seat Row (Y)")
    plt.colorbar(label="State")
    plt.tight_layout()
    plt.savefig(out_path / "seat_occupancy_heatmap.png", dpi=160)
    plt.close()

    print("Benchmark complete. Summary written to outputs/benchmark_summary.csv")
    for row in metrics:
        print(row)


if __name__ == "__main__":
    run_benchmark()
