from typing import Dict, List, Optional, Tuple
from mesa import Agent


class LocalizationAgent(Agent):
    """Provides current city/branch context for users."""

    def __init__(self, unique_id, model, city: str = "Dehiwala"):
        super().__init__(unique_id, model)
        self.city = city

    def get_city(self) -> str:
        return self.city


class ProviderAgent(Agent):
    """Answers schedule queries via the SQLite Transducer layer."""

    def __init__(self, unique_id, model, city: str, cinema_name: str):
        super().__init__(unique_id, model)
        self.city = city
        self.cinema_name = cinema_name

    def search_shows(
        self, genre: Optional[str] = None, max_price_lkr: Optional[int] = None
    ):
        return self.model.transducer.query_schedules(
            city=self.city,
            genre=genre,
            max_price_lkr=max_price_lkr,
        )


class GroupMemberAgent(Agent):
    """Represents a friend in a group booking with preferences & lock tracking."""

    def __init__(
        self,
        unique_id,
        model,
        group_id: str,
        preferred_genre: str,
        max_price_lkr: int,
        preferred_row: int,
    ):
        super().__init__(unique_id, model)
        self.group_id = group_id
        self.preferred_genre = preferred_genre
        self.max_price_lkr = max_price_lkr
        self.preferred_row = preferred_row
        self.booking_status: int = 0  # 0 = unbooked, 1 = booked
        self.assigned_seat: Optional[Tuple[int, int]] = None
        self.attempts: int = 0
        self.collisions_avoided: int = 0

    def step(self) -> None:
        if self.booking_status == 1 or self.assigned_seat is not None:
            return
        if self.group_id:
            return  # Managed by OrganizerAgent contiguous reservation
        self.attempts += 1
        seat = self.model.request_member_seat(self)
        if seat is not None:
            self.assigned_seat = seat
            self.booking_status = 1


class OrganizerAgent(Agent):
    """Coordinates group preferences, Yellow Pages lookup, contiguous holds, and unconfirmation."""

    def __init__(
        self,
        unique_id,
        model,
        group_id: str,
        city: str,
        members: List[GroupMemberAgent],
        min_preference_score: float = 0.5,
    ):
        super().__init__(unique_id, model)
        self.group_id = group_id
        self.city = city
        self.members = members
        self.min_preference_score = min_preference_score
        self.selected_show: Optional[Dict] = None
        self.confirmed: bool = False
        self.preference_score: float = 0.0

    def unconfirm(self) -> bool:
        """Roll back this group's confirmed reservation via the model."""
        return self.model.unconfirm_group(self.group_id)

    def step(self) -> None:
        self.model.release_expired_holds()
        if self.confirmed:
            return

        providers = self.model.yellow_pages.search("cinema-schedules", city=self.city)
        if not providers:
            return

        avg_budget = sum(m.max_price_lkr for m in self.members) / max(
            len(self.members), 1
        )
        genre_counts: Dict[str, int] = {}
        for m in self.members:
            genre_counts[m.preferred_genre] = genre_counts.get(m.preferred_genre, 0) + 1
        top_genre = max(genre_counts, key=genre_counts.get)

        shows = self.model.transducer.query_schedules(city=self.city)
        if not shows:
            return

        def score_show(show: Dict) -> float:
            genre_score = 1.0 if show["genre"].lower() == top_genre.lower() else 0.3
            budget_score = 1.0 if show["price_lkr"] <= avg_budget else 0.2
            return round(0.6 * genre_score + 0.4 * budget_score, 3)

        best_show = max(shows, key=score_show)
        self.selected_show = best_show
        self.preference_score = score_show(best_show)

        if self.preference_score < self.min_preference_score:
            self.model.unconfirm_group(self.group_id)
            return

        seats = self.model.reserve_contiguous_group(
            group_id=self.group_id,
            members=self.members,
            ttl_steps=3,
        )
        if not seats:
            self.model.unconfirm_group(self.group_id)
            return

        for member, seat in zip(self.members, seats):
            member.assigned_seat = seat
            member.booking_status = 1
        self.confirmed = True
