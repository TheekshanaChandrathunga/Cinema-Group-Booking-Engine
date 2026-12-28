from typing import Dict, List, Optional, Tuple
from mesa import Model
from mesa.time import RandomActivation
from mesa.space import MultiGrid
from mesa.datacollection import DataCollector

from src.transducer_db import ScheduleTransducerDB
from src.yellow_pages import YellowPagesRegistry, ServiceDescription
from src.agents import (
    LocalizationAgent,
    ProviderAgent,
    GroupMemberAgent,
    OrganizerAgent,
)


class CoordinatedCinemaModel(Model):
    """Upgraded pre-Mesa-3.x cinema model with atomic seat locks, TTL expiry, and group scoring."""

    def __init__(
        self,
        width: int = 10,
        height: int = 10,
        num_groups: int = 4,
        group_size: int = 3,
        city: str = "Dehiwala",
        db_path: str = "data/cinema_schedules.db",
        seed: int = 42,
    ):
        super().__init__(seed=seed)
        self.width = width
        self.height = height
        self.city = city
        self.current_step = 0
        self.collision_count = 0
        self.expired_holds_count = 0

        self.grid = MultiGrid(width, height, torus=False)
        self.schedule = RandomActivation(self)
        self.transducer = ScheduleTransducerDB(db_path=db_path)
        self.yellow_pages = YellowPagesRegistry()

        # Seat state map: (x, y) -> {"state": "AVAILABLE"|"HELD"|"BOOKED", "owner": id, "expires_at": step}
        self.seat_state: Dict[Tuple[int, int], Dict] = {
            (x, y): {"state": "AVAILABLE", "owner": None, "expires_at": None}
            for x in range(width)
            for y in range(height)
        }

        # Register provider in Yellow Pages
        provider = ProviderAgent(
            "provider_1", self, city=city, cinema_name="Liberty Lite"
        )
        self.yellow_pages.register(
            "provider_1",
            ServiceDescription(
                service_type="cinema-schedules",
                ontology="cinema-onto",
                language="fipa-sl",
                protocol="fipa-request",
                properties={"city": city},
            ),
        )
        self.schedule.add(provider)

        loc_agent = LocalizationAgent("loc_1", self, city=city)
        self.schedule.add(loc_agent)

        genres = ["Sci-Fi", "Thriller", "Drama"]
        self.organizers: List[OrganizerAgent] = []
        self.members: List[GroupMemberAgent] = []

        for g in range(num_groups):
            group_id = f"G{g + 1}"
            members: List[GroupMemberAgent] = []
            preferred_row = int(self.random.randrange(0, height))
            genre = genres[g % len(genres)]
            for m in range(group_size):
                uid = f"{group_id}_M{m + 1}"
                agent = GroupMemberAgent(
                    unique_id=uid,
                    model=self,
                    group_id=group_id,
                    preferred_genre=genre,
                    max_price_lkr=2200,
                    preferred_row=preferred_row,
                )
                members.append(agent)
                self.members.append(agent)
                self.schedule.add(agent)

            organizer = OrganizerAgent(
                f"org_{group_id}", self, group_id=group_id, city=city, members=members
            )
            self.organizers.append(organizer)
            self.schedule.add(organizer)

        self.datacollector = DataCollector(
            model_reporters={
                "BookedSeats": lambda m: sum(
                    1 for s in m.seat_state.values() if s["state"] == "BOOKED"
                ),
                "HeldSeats": lambda m: sum(
                    1 for s in m.seat_state.values() if s["state"] == "HELD"
                ),
                "Collisions": lambda m: m.collision_count,
                "ConfirmedGroups": lambda m: sum(
                    1 for o in m.organizers if o.confirmed
                ),
            },
            agent_reporters={"Booking": "booking_status"},
        )

    def unconfirm_group(self, group_id: str) -> bool:
        org = next((o for o in self.organizers if o.group_id == group_id), None)
        if org is None:
            return False

        for member in org.members:
            seat = member.assigned_seat
            if seat is not None:
                info = self.seat_state.get(seat)
                if info and info.get("owner") == member.unique_id:
                    self.seat_state[seat] = {
                        "state": "AVAILABLE",
                        "owner": None,
                        "expires_at": None,
                    }
                if member.pos is not None:
                    self.grid.remove_agent(member)
            member.assigned_seat = None
            member.booking_status = 0

        org.confirmed = False
        return True

    def release_expired_holds(self) -> None:
        for coord, info in self.seat_state.items():
            if (
                info["state"] == "HELD"
                and info["expires_at"] is not None
                and self.current_step >= info["expires_at"]
            ):
                self.seat_state[coord] = {
                    "state": "AVAILABLE",
                    "owner": None,
                    "expires_at": None,
                }
                self.expired_holds_count += 1

    def reserve_contiguous_group(
        self,
        group_id: str,
        members: List[GroupMemberAgent],
        ttl_steps: int = 3,
    ) -> Optional[List[Tuple[int, int]]]:
        needed = len(members)
        preferred_row = members[0].preferred_row
        row_order = [preferred_row] + [
            r for r in range(self.height) if r != preferred_row
        ]

        for y in row_order:
            for start_x in range(self.width - needed + 1):
                block = [(start_x + dx, y) for dx in range(needed)]
                if all(
                    self.seat_state[coord]["state"] == "AVAILABLE" for coord in block
                ):
                    for member, coord in zip(members, block):
                        self.seat_state[coord] = {
                            "state": "BOOKED",
                            "owner": member.unique_id,
                            "expires_at": self.current_step + ttl_steps,
                        }
                        if not member.pos:
                            self.grid.place_agent(member, coord)
                        else:
                            self.grid.move_agent(member, coord)
                    return block
        self.collision_count += 1
        return None

    def request_member_seat(
        self, member: GroupMemberAgent
    ) -> Optional[Tuple[int, int]]:
        if member.assigned_seat is not None:
            return member.assigned_seat
        x = int(self.random.randrange(0, self.width))
        y = int(self.random.randrange(0, self.height))
        info = self.seat_state[(x, y)]
        if info["state"] == "AVAILABLE":
            info["state"] = "BOOKED"
            info["owner"] = member.unique_id
            if not member.pos:
                self.grid.place_agent(member, (x, y))
            else:
                self.grid.move_agent(member, (x, y))
            return (x, y)
        member.collisions_avoided += 1
        self.collision_count += 1
        return None

    def step(self) -> None:
        self.current_step += 1
        self.release_expired_holds()
        self.datacollector.collect(self)
        self.schedule.step()
