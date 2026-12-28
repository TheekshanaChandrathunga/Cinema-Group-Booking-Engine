from dataclasses import dataclass


@dataclass(frozen=True)
class Address:
    city: str
    street: str
    number: int


@dataclass(frozen=True)
class Cinema:
    name: str
    address: Address
    hall_tier: str


@dataclass(frozen=True)
class Movie:
    title: str
    genre: str
    duration_min: int


@dataclass(frozen=True)
class IsScheduled:
    movie: Movie
    cinema: Cinema
    showtime: str
    price_lkr: int


@dataclass(frozen=True)
class LocatePhone:
    phone_number: str
