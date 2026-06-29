from __future__ import annotations

import unittest

from agents.flight_agent import FlightAgent
from agents.hotel_agent import HotelAgent
from models.schemas import (
    Destination,
    DestinationRecommendation,
    Flight,
    Hotel,
    TravelPlanState,
    TravelStyle,
    UserPreferences,
)
from tools.flight_search import rank_flights, search_flights
from tools.hotel_search import rank_hotels, search_hotels


class FlightHotelSearchTests(unittest.TestCase):
    def test_search_flights_filters_by_route_date_and_budget(self) -> None:
        flights = search_flights(
            "Frankfurt",
            "Shanghai",
            "2026-06-15",
            max_budget=600,
        )

        self.assertGreaterEqual(len(flights), 2)
        self.assertTrue(all(f.departure_city == "Frankfurt" for f in flights))
        self.assertTrue(all(f.arrival_city == "Shanghai" for f in flights))
        self.assertTrue(all(f.price <= 600 for f in flights))

    def test_search_flights_supports_main_european_departure_cities(self) -> None:
        for departure_city in ["London", "Munich", "Stuttgart"]:
            with self.subTest(departure_city=departure_city):
                flights = search_flights(
                    departure_city,
                    "Shanghai",
                    "2026-06-15",
                )

                self.assertGreaterEqual(len(flights), 1)
                self.assertEqual(flights[0].departure_city, departure_city)
                self.assertEqual(flights[0].arrival_city, "Shanghai")

    def test_search_flights_has_options_through_end_of_july(self) -> None:
        flights = search_flights(
            "London",
            "Shanghai",
            "2026-07-27",
            max_budget=900,
        )

        self.assertGreaterEqual(len(flights), 1)
        self.assertTrue(all(f.departure_city == "London" for f in flights))
        self.assertTrue(all(f.arrival_city == "Shanghai" for f in flights))

    def test_rank_flights_balances_price_duration_and_stops(self) -> None:
        cheap_slow = Flight(
            airline="Budget Connect",
            flight_no="BC100",
            departure_city="Frankfurt",
            arrival_city="Shanghai",
            departure_time="2026-06-15T08:00:00",
            arrival_time="2026-06-16T12:00:00",
            price=400,
            duration_hours=23,
            stops=2,
        )
        direct_value = Flight(
            airline="Direct Air",
            flight_no="DA200",
            departure_city="Frankfurt",
            arrival_city="Shanghai",
            departure_time="2026-06-15T12:00:00",
            arrival_time="2026-06-16T06:00:00",
            price=575,
            duration_hours=11.5,
            stops=0,
        )

        ranked = rank_flights([cheap_slow, direct_value], budget_share=650)

        self.assertEqual(ranked[0].flight_no, "DA200")

    def test_search_hotels_filters_by_city_date_budget_and_rating(self) -> None:
        hotels = search_hotels(
            "Shanghai",
            "2026-06-15",
            "2026-06-22",
            max_nightly_budget=125,
            min_rating=7.6,
        )

        self.assertGreaterEqual(len(hotels), 1)
        self.assertTrue(all(h.city == "Shanghai" for h in hotels))
        self.assertTrue(all(h.price_per_night <= 125 for h in hotels))
        self.assertTrue(all(h.user_rating >= 7.6 for h in hotels))

    def test_search_hotels_has_options_through_end_of_july(self) -> None:
        hotels = search_hotels(
            "Shanghai",
            "2026-07-20",
            "2026-07-31",
            max_nightly_budget=125,
            min_rating=7.6,
        )

        self.assertGreaterEqual(len(hotels), 1)
        self.assertTrue(all(h.city == "Shanghai" for h in hotels))

    def test_rank_hotels_balances_rating_location_and_price(self) -> None:
        cheap_far = Hotel(
            name="Cheap Far Hotel",
            city="Shanghai",
            star_rating=3.0,
            user_rating=7.2,
            price_per_night=30,
            amenities=["WiFi"],
            distance_to_center_km=4.8,
        )
        central_value = Hotel(
            name="Central Value Hotel",
            city="Shanghai",
            star_rating=3.5,
            user_rating=8.5,
            price_per_night=78,
            amenities=["WiFi", "Breakfast"],
            distance_to_center_km=0.5,
        )

        ranked = rank_hotels([cheap_far, central_value], nightly_budget=100)

        self.assertEqual(ranked[0].name, "Central Value Hotel")


class FlightHotelAgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_flight_and_hotel_agents_write_results_to_state(self) -> None:
        destination = Destination(city="Shanghai", country="China")
        state = TravelPlanState(
            preferences=UserPreferences(
                budget=2000,
                travel_style=TravelStyle.COMFORT,
                departure_city="Frankfurt",
                start_date="2026-06-15",
                end_date="2026-06-22",
                num_travelers=1,
            ),
            destination_rec=DestinationRecommendation(
                destinations=[destination],
                selected=destination,
                reasoning="Unit test destination.",
            ),
        )

        state = await FlightAgent().run(state)
        state = await HotelAgent().run(state)

        self.assertIsNotNone(state.flight_result)
        self.assertIsNotNone(state.hotel_result)
        self.assertIsNotNone(state.flight_result.recommended_outbound)
        self.assertIsNotNone(state.flight_result.recommended_return)
        self.assertIsNotNone(state.hotel_result.recommended)
        self.assertGreater(state.flight_result.total_flight_cost, 0)
        self.assertGreater(state.hotel_result.total_hotel_cost, 0)

    async def test_hotel_agent_calculates_room_count_from_travelers(self) -> None:
        destination = Destination(city="Shanghai", country="China")
        state = TravelPlanState(
            preferences=UserPreferences(
                budget=3000,
                travel_style=TravelStyle.COMFORT,
                departure_city="London",
                start_date="2026-06-15",
                end_date="2026-06-22",
                num_travelers=3,
            ),
            destination_rec=DestinationRecommendation(
                destinations=[destination],
                selected=destination,
                reasoning="Unit test destination.",
            ),
        )

        state = await HotelAgent().run(state)

        rooms = 2
        expected = state.hotel_result.recommended.price_per_night * state.hotel_result.total_nights * rooms
        self.assertEqual(state.hotel_result.total_hotel_cost, expected)


if __name__ == "__main__":
    unittest.main()
