from __future__ import annotations

import asyncio
import inspect
import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from agents.activity_agent import ActivityAgent
from agents.budget_agent import BudgetAgent
from api.app import app as fastapi_app
from api import auth_router, chat_api, storage
from config.settings import settings
from models.schemas import (
    Activity,
    ActivitySearchResult,
    BudgetBreakdown,
    DayPlan,
    Destination,
    DestinationRecommendation,
    Flight,
    FlightSearchResult,
    Hotel,
    HotelSearchResult,
    PlanningState,
    TravelPlanState,
    TravelStyle,
    UserPreferences,
)
from orchestrator.budget_loop import BudgetLoopController
from orchestrator.pipeline import quick_plan


def preferences(travelers: int = 1) -> UserPreferences:
    return UserPreferences(
        budget=1_000,
        travel_style=TravelStyle.COMFORT,
        departure_city="London",
        start_date="2026-06-01",
        end_date="2026-06-03",
        num_travelers=travelers,
    )


def flight(number: str, price: float) -> Flight:
    return Flight(
        airline="Test Air",
        flight_no=number,
        departure_city="A",
        arrival_city="B",
        departure_time="2026-06-01T10:00:00",
        arrival_time="2026-06-01T12:00:00",
        price=price,
        duration_hours=2,
    )


class RegressionTests(unittest.TestCase):
    def test_root_route_does_not_depend_on_missing_static_ui(self):
        client = TestClient(fastapi_app)

        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["service"], "travel-planner")

    def test_saved_plans_are_always_scoped_to_the_owner(self):
        original_db_path = storage.DB_PATH
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                storage.DB_PATH = Path(temp_dir) / "saved_plans.db"
                storage.init_db()
                alice_plan = storage.save_plan("Alice", "Shanghai", {"days": []}, "alice")
                storage.save_plan("Bob", "Chengdu", {"days": []}, "bob")

                self.assertEqual([plan["id"] for plan in storage.list_plans("alice")], [alice_plan["id"]])
                self.assertIsNone(storage.get_plan(alice_plan["id"], "bob"))
                self.assertFalse(storage.delete_plan(alice_plan["id"], "bob"))
                self.assertIsNotNone(storage.get_plan(alice_plan["id"], "alice"))
        finally:
            storage.DB_PATH = original_db_path

    def test_eur_defaults_and_common_budget_phrases(self):
        self.assertEqual(chat_api._extract_params("帮我规划上海之旅")["budget"], settings.DEFAULT_BUDGET_EUR)
        self.assertEqual(chat_api._extract_params("我想花500欧元去上海")["budget"], 500)
        self.assertEqual(chat_api._extract_params("我准备用了600预算")["budget"], 600)
        self.assertEqual(chat_api._extract_params("I can spend EUR 750 预算")["budget"], 750)
        self.assertAlmostEqual(
            chat_api._extract_params("我打算用5000元去上海")["budget"],
            5000 * settings.CNY_TO_EUR_RATE,
        )
        self.assertAlmostEqual(
            chat_api._extract_params("这次消费了2000人民币用于旅行")["budget"],
            2000 * settings.CNY_TO_EUR_RATE,
        )
        self.assertEqual(
            inspect.signature(quick_plan).parameters["budget"].default,
            settings.DEFAULT_BUDGET_EUR,
        )
        self.assertEqual(
            settings.DESTINATION_COST_EUR,
            {"low": 800.0, "medium": 2000.0, "high": 4500.0},
        )

    def test_partial_llm_itinerary_falls_back_for_every_day(self):
        agent = ActivityAgent()

        async def partial_response(*args, **kwargs):
            return json.dumps({
                "day_1": {
                    "activities": [{"name": "Museum", "time": "09:00", "cost": 10}],
                },
            })

        agent.call_llm = partial_response
        destination = Destination(city="Shanghai", country="China")
        state = TravelPlanState(
            preferences=preferences(),
            destination_rec=DestinationRecommendation(
                destinations=[destination],
                selected=destination,
            ),
        )
        state = asyncio.run(agent.execute(state))
        self.assertEqual(len(state.activity_result.day_plans), 2)
        self.assertTrue(all(day.activities for day in state.activity_result.day_plans))

    def test_preferences_reject_invalid_or_reversed_dates(self):
        with self.assertRaises(ValidationError):
            UserPreferences(
                budget=1000,
                departure_city="London",
                start_date="not-a-date",
                end_date="2026-06-03",
            )
        with self.assertRaises(ValidationError):
            UserPreferences(
                budget=1000,
                departure_city="London",
                start_date="2026-06-03",
                end_date="2026-06-01",
            )

    def test_budget_loop_runs_search_once(self):
        class Parallel:
            calls = 0

            async def run(self, state):
                self.calls += 1
                return state

        class Budget:
            calls = 0

            async def run(self, state):
                self.calls += 1
                state.state = PlanningState.COMPLETED if self.calls == 3 else PlanningState.ADJUSTING
                return state

        parallel = Parallel()
        controller = BudgetLoopController(parallel, Budget(), max_retries=3)
        asyncio.run(controller.run(TravelPlanState(preferences=preferences())))
        self.assertEqual(parallel.calls, 1, "adjustment rounds must not regenerate random search results")

    def test_budget_parser_keeps_euros_and_converts_explicit_rmb(self):
        self.assertEqual(chat_api._extract_params("预算500欧元去上海")["budget"], 500)
        self.assertAlmostEqual(
            chat_api._extract_params("预算5000元去上海")["budget"],
            5000 * chat_api.settings.CNY_TO_EUR_RATE,
        )

    def test_higher_budget_handler_awaits_pipeline(self):
        old_state = SimpleNamespace(selected_destination=SimpleNamespace(city="Shanghai"))
        new_state = SimpleNamespace(selected_destination=SimpleNamespace(city="Shanghai"))
        session = {
            "state": old_state,
            "params": {
                "budget": 1_000,
                "departure_city": "London",
                "start_date": "2026-06-01",
                "end_date": "2026-06-03",
                "num_travelers": 1,
                "interests": [],
            },
        }

        class Pipeline:
            async def run(self, prefs):
                self.prefs = prefs
                return new_state

        with patch.object(chat_api, "TravelPlanningPipeline", return_value=Pipeline()), \
             patch.object(chat_api, "_generate_reply", return_value="done"), \
             patch.object(chat_api, "_build_summary", return_value={}):
            response = asyncio.run(chat_api._handle_higher_budget(session))

        self.assertIn("€1500", response.reply)
        self.assertIs(session["state"], new_state)

    def test_jwt_secret_fails_closed(self):
        with patch.dict(os.environ, {"JWT_SECRET": ""}):
            with self.assertRaises(HTTPException) as raised:
                auth_router._make_token("user", "user@example.test")
        self.assertEqual(raised.exception.status_code, 503)

    def test_activity_adjustment_removes_items_without_repricing(self):
        paid = Activity(name="Paid", price=50, category="experience")
        meal = Activity(name="Meal", price=20, category="food")
        free = Activity(name="Free", price=0)
        result = ActivitySearchResult(
            day_plans=[DayPlan(date="2026-06-01", activities=[paid, meal, free], day_cost=140)],
            total_activity_cost=140,
        )
        state = TravelPlanState(
            preferences=preferences(2),
            activity_result=result,
            budget_breakdown=BudgetBreakdown(over_budget_amount=70),
            adjustment_round=1,
        )
        BudgetAgent._apply_adjustments(state)
        self.assertEqual(paid.price, 50)
        self.assertEqual(meal.price, 20)
        self.assertNotIn(paid, result.day_plans[0].activities)
        self.assertEqual(result.total_activity_cost, 40)

    def test_hotel_and_flight_adjustments_select_real_candidates(self):
        current = Hotel(name="Current", city="Shanghai", price_per_night=200)
        cheaper = Hotel(name="Cheaper", city="Shanghai", price_per_night=140)
        hotel_result = HotelSearchResult(
            hotels=[current, cheaper], recommended=current, total_nights=2, total_hotel_cost=400,
        )
        hotel_state = TravelPlanState(
            preferences=preferences(), hotel_result=hotel_result,
            budget_breakdown=BudgetBreakdown(over_budget_amount=80), adjustment_round=2,
        )
        BudgetAgent._apply_adjustments(hotel_state)
        self.assertIs(hotel_result.recommended, cheaper)
        self.assertEqual(hotel_result.total_hotel_cost, 280)
        self.assertEqual(cheaper.price_per_night, 140)

        outbound_current, outbound_cheaper = flight("OUT1", 300), flight("OUT2", 220)
        return_current, return_cheaper = flight("RET1", 300), flight("RET2", 210)
        flight_result = FlightSearchResult(
            outbound_flights=[outbound_current, outbound_cheaper],
            return_flights=[return_current, return_cheaper],
            recommended_outbound=outbound_current,
            recommended_return=return_current,
            total_flight_cost=600,
        )
        flight_state = TravelPlanState(
            preferences=preferences(), flight_result=flight_result,
            budget_breakdown=BudgetBreakdown(over_budget_amount=100), adjustment_round=3,
        )
        BudgetAgent._apply_adjustments(flight_state)
        self.assertLessEqual(flight_result.total_flight_cost, 500)
        self.assertIn(flight_result.recommended_outbound, flight_result.outbound_flights)
        self.assertIn(flight_result.recommended_return, flight_result.return_flights)
        self.assertEqual(outbound_cheaper.price, 220)

    def test_budget_adjustment_combines_quantified_real_candidates(self):
        high_activity = Activity(name="Premium tour", price=100, category="experience")
        medium_activity = Activity(name="Museum ticket", price=70, category="sightseeing")
        free_activity = Activity(name="City walk", price=0, category="sightseeing")
        activity_result = ActivitySearchResult(
            day_plans=[
                DayPlan(
                    date="2026-06-01",
                    activities=[high_activity, medium_activity, free_activity],
                    day_cost=170,
                ),
            ],
            total_activity_cost=170,
        )

        current_hotel = Hotel(name="Current", city="Shanghai", price_per_night=200)
        cheaper_hotel = Hotel(name="Cheaper", city="Shanghai", price_per_night=140)
        hotel_result = HotelSearchResult(
            hotels=[current_hotel, cheaper_hotel],
            recommended=current_hotel,
            total_nights=2,
            total_hotel_cost=400,
        )

        outbound_current = flight("OUT1", 300)
        outbound_cheaper = flight("OUT2", 220)
        return_current = flight("RET1", 300)
        flight_result = FlightSearchResult(
            outbound_flights=[outbound_current, outbound_cheaper],
            return_flights=[return_current],
            recommended_outbound=outbound_current,
            recommended_return=return_current,
            total_flight_cost=600,
        )

        state = TravelPlanState(
            preferences=preferences(),
            activity_result=activity_result,
            hotel_result=hotel_result,
            flight_result=flight_result,
            budget_breakdown=BudgetBreakdown(over_budget_amount=180),
            adjustment_round=1,
        )

        plan = BudgetAgent._best_quantitative_plan(state, 180)
        self.assertEqual([option.category for option in plan], ["activities", "flights"])
        self.assertEqual(sum(option.saving for option in plan), 180)

        BudgetAgent._apply_adjustments(state)

        self.assertNotIn(high_activity, activity_result.day_plans[0].activities)
        self.assertIn(medium_activity, activity_result.day_plans[0].activities)
        self.assertIs(hotel_result.recommended, current_hotel)
        self.assertIs(flight_result.recommended_outbound, outbound_cheaper)
        self.assertEqual(flight_result.total_flight_cost, 520)


if __name__ == "__main__":
    unittest.main()
