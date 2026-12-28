import tkinter as tk
from tkinter import ttk
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from src.model import CoordinatedCinemaModel


class CinemaBookingUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Cinema Group-Booking Multi-Agent UI")

        self.city_var = tk.StringVar(value="Dehiwala")
        self.groups_var = tk.IntVar(value=4)
        self.size_var = tk.IntVar(value=3)

        controls = ttk.Frame(root, padding=8)
        controls.pack(fill=tk.X)

        ttk.Label(controls, text="City:").pack(side=tk.LEFT)
        ttk.Combobox(
            controls,
            textvariable=self.city_var,
            values=["Dehiwala", "Mount Lavinia", "Colombo", "Ratmalana"],
            width=14,
            state="readonly",
        ).pack(side=tk.LEFT, padx=4)

        ttk.Label(controls, text="Groups:").pack(side=tk.LEFT)
        ttk.Spinbox(
            controls, from_=1, to=8, textvariable=self.groups_var, width=5
        ).pack(side=tk.LEFT, padx=4)

        ttk.Label(controls, text="Size:").pack(side=tk.LEFT)
        ttk.Spinbox(controls, from_=1, to=5, textvariable=self.size_var, width=5).pack(
            side=tk.LEFT, padx=4
        )

        ttk.Button(controls, text="Reset", command=self.reset_model).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(controls, text="Step +1", command=self.step_once).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(controls, text="Run 5 Steps", command=self.run_five).pack(
            side=tk.LEFT, padx=4
        )

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(root, textvariable=self.status_var, padding=(8, 0)).pack(anchor=tk.W)

        self.fig = Figure(figsize=(6, 4.5), dpi=110)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.model = None
        self.reset_model()

    def reset_model(self):
        self.model = CoordinatedCinemaModel(
            width=10,
            height=10,
            num_groups=int(self.groups_var.get()),
            group_size=int(self.size_var.get()),
            city=self.city_var.get(),
            seed=42,
        )
        self.render()

    def step_once(self):
        self.model.step()
        self.render()

    def run_five(self):
        for _ in range(5):
            self.model.step()
        self.render()

    def render(self):
        grid_img = np.zeros((self.model.height, self.model.width))
        for (x, y), info in self.model.seat_state.items():
            if info["state"] == "BOOKED":
                grid_img[y, x] = 1.0
            elif info["state"] == "HELD":
                grid_img[y, x] = 0.5

        self.ax.clear()
        self.ax.imshow(grid_img, origin="lower", cmap="YlGnBu", vmin=0, vmax=1)
        self.ax.set_title(f"{self.model.city} Hall — Step {self.model.current_step}")
        self.ax.set_xlabel("Seat Column (X)")
        self.ax.set_ylabel("Seat Row (Y)")
        self.canvas.draw()

        booked = sum(
            1 for s in self.model.seat_state.values() if s["state"] == "BOOKED"
        )
        confirmed = sum(1 for o in self.model.organizers if o.confirmed)
        shows = self.model.transducer.query_schedules(city=self.model.city)
        top_show = shows[0]["movie_title"] if shows else "None"
        self.status_var.set(
            f"Booked: {booked} | Confirmed Groups: {confirmed}/{len(self.model.organizers)} | "
            f"Collisions: {self.model.collision_count} | DB Show: {top_show}"
        )


if __name__ == "__main__":
    app_root = tk.Tk()
    CinemaBookingUI(app_root)
    app_root.mainloop()
