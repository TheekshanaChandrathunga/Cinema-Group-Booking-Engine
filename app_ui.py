import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import streamlit as st

from src.model import CoordinatedCinemaModel

st.set_page_config(page_title="Cinema Group-Booking Multi-Agent System", layout="wide")
st.title("Multi-Agent Cinema Group-Booking Engine")
st.caption(
    "Live showcase of CoordinatedCinemaModel, YellowPagesRegistry, and ScheduleTransducerDB"
)

# Sidebar Controls
st.sidebar.header("Simulation Controls")
city = st.sidebar.selectbox(
    "City (LocalizationAgent)", ["Dehiwala", "Mount Lavinia", "Colombo", "Ratmalana"]
)
num_groups = st.sidebar.slider("Number of Groups", 1, 8, 4)
group_size = st.sidebar.slider("Group Size", 1, 5, 3)
seed = st.sidebar.number_input("Seed", min_value=1, value=42, step=1)

# Initialize or Reset Model in Session State
params = (city, num_groups, group_size, seed)
if "model" not in st.session_state or st.session_state.get("params") != params:
    st.session_state.model = CoordinatedCinemaModel(
        width=10,
        height=10,
        num_groups=num_groups,
        group_size=group_size,
        city=city,
        seed=int(seed),
    )
    st.session_state.params = params

col_b1, col_b2, col_b3 = st.sidebar.columns(3)
if col_b1.button("Step +1"):
    st.session_state.model.step()
if col_b2.button("Run 5"):
    for _ in range(5):
        st.session_state.model.step()
if col_b3.button("Reset"):
    st.session_state.model = CoordinatedCinemaModel(
        width=10,
        height=10,
        num_groups=num_groups,
        group_size=group_size,
        city=city,
        seed=int(seed),
    )
    st.rerun()

model = st.session_state.model

# Unconfirm Group Controls
st.sidebar.divider()
st.sidebar.header("Group Confirmation Controls")
group_ids = [o.group_id for o in model.organizers]
target_group = st.sidebar.selectbox("Group to Unconfirm", group_ids)
if st.sidebar.button("Unconfirm Group"):
    model.unconfirm_group(target_group)
    st.rerun()

# KPI Row
booked = sum(1 for s in model.seat_state.values() if s["state"] == "BOOKED")
held = sum(1 for s in model.seat_state.values() if s["state"] == "HELD")
confirmed = sum(1 for o in model.organizers if o.confirmed)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Current Step", model.current_step)
k2.metric("Booked Seats", booked)
k3.metric("Held Seats (TTL)", held)
k4.metric("Confirmed Groups", f"{confirmed}/{len(model.organizers)}")
k5.metric("Collisions Avoided", model.collision_count)

st.divider()

# Main Layout: Labeled Grid + Decisions / Registry / Audit
left, right = st.columns([1.15, 1])

with left:
    st.subheader(f"{city} Hall — Confirmed Group Seats")
    group_to_num = {org.group_id: idx + 1 for idx, org in enumerate(model.organizers)}
    grid_ids = np.zeros((model.height, model.width), dtype=int)
    grid_labels = np.empty((model.height, model.width), dtype=object)
    grid_labels[:] = ""

    for (x, y), info in model.seat_state.items():
        if info["state"] == "BOOKED" and info["owner"]:
            gid = str(info["owner"]).split("_")[0]
            grid_ids[y, x] = group_to_num.get(gid, 99)
            grid_labels[y, x] = gid
        elif info["state"] == "HELD":
            grid_ids[y, x] = -1
            grid_labels[y, x] = "H"

    palette = ["#f4f6f8", "#60a3c4"] + list(plt.get_cmap("tab20").colors)
    cmap = ListedColormap(palette[: len(group_to_num) + 2])
    shifted_ids = grid_ids + 1  # -1->0 (HELD), 0->1 (FREE), 1..N->2..N+1 (GROUPS)

    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(
        shifted_ids,
        origin="lower",
        cmap=cmap,
        vmin=0,
        vmax=len(group_to_num) + 1,
    )

    # Draw seat borders and labels
    ax.set_xticks(np.arange(-0.5, model.width, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, model.height, 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.2)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_xticks(range(model.width))
    ax.set_yticks(range(model.height))
    ax.set_xlabel("Seat Column (X)")
    ax.set_ylabel("Seat Row (Y)")
    ax.set_title(f"{city} Hall — Step {model.current_step}")

    for y in range(model.height):
        for x in range(model.width):
            if grid_labels[y, x]:
                ax.text(
                    x,
                    y,
                    grid_labels[y, x],
                    ha="center",
                    va="center",
                    color="white" if grid_ids[y, x] > 0 else "#111827",
                    fontsize=8,
                    fontweight="bold",
                )

    st.pyplot(fig)
    plt.close(fig)

with right:
    st.subheader("OrganizerAgent Decisions")
    org_rows = []
    for org in model.organizers:
        org_rows.append(
            {
                "Group": org.group_id,
                "Confirmed": org.confirmed,
                "Selected Movie": (
                    org.selected_show["movie_title"] if org.selected_show else "-"
                ),
                "Showtime": org.selected_show["showtime"] if org.selected_show else "-",
                "Score": org.preference_score,
                "Assigned Seats": [
                    m.assigned_seat for m in org.members if m.assigned_seat
                ],
            }
        )
    st.dataframe(pd.DataFrame(org_rows), use_container_width=True, hide_index=True)

    st.subheader("Yellow Pages & Transducer DB")
    providers = model.yellow_pages.search("cinema-schedules", city=city)
    st.write(f"**Active ProviderAgent:** `{providers}`")
    schedules = model.transducer.query_schedules(city=city)
    st.dataframe(pd.DataFrame(schedules), use_container_width=True, hide_index=True)

st.divider()

# Confirmation Audit Table
audit_rows = []
for m in model.members:
    seat = m.assigned_seat
    state_ok = (
        seat is not None
        and model.seat_state[seat]["state"] == "BOOKED"
        and model.seat_state[seat]["owner"] == m.unique_id
    )
    grid_ok = seat is not None and (m in model.grid.get_cell_list_contents([seat]))
    audit_rows.append(
        {
            "Member": m.unique_id,
            "Group": m.group_id,
            "Seat": seat,
            "Status": m.booking_status,
            "State Match": state_ok,
            "Grid Match": grid_ok,
            "CONFIRMED": bool(m.booking_status == 1 and state_ok and grid_ok),
        }
    )

st.subheader("Booking Confirmation Audit")
audit_df = pd.DataFrame(audit_rows)
st.dataframe(audit_df, use_container_width=True, hide_index=True)
st.caption(
    f"Confirmed Members: {int(audit_df['CONFIRMED'].sum())}/{len(audit_df)}"
    if not audit_df.empty
    else "No members initialized."
)
