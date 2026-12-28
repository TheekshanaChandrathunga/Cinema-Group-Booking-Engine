from src.model import CoordinatedCinemaModel


def test_no_double_bookings_in_grid():
    model = CoordinatedCinemaModel(width=10, height=10, num_groups=4, group_size=3, city="Dehiwala", seed=42)
    for _ in range(5):
        model.step()

    for x in range(model.width):
        for y in range(model.height):
            contents = model.grid.get_cell_list_contents([(x, y)])
            assert len(contents) <= 1, f"Duplicate occupancy at {(x, y)}"


def test_group_confirmation_and_transducer():
    model = CoordinatedCinemaModel(width=10, height=10, num_groups=2, group_size=3, city="Dehiwala", seed=42)
    model.step()
    assert any(org.confirmed for org in model.organizers)
    org_shows = model.transducer.query_schedules(city="Dehiwala")
    assert len(org_shows) >= 1
