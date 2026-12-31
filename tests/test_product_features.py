from decimal import Decimal

from agent.config import settings
from agent.database import initialize_database, get_connection
from agent.product_features import (
    AchievementCreate,
    AchievementDecision,
    SimulatedTransactionCreate,
    get_achievements,
    get_departments,
    get_simulated_portfolio,
    initialize_product_features,
    post_achievement,
    decide_achievement,
    post_simulated_transaction,
    get_mission_schedules,
)


def initialize_test_database(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "agent_data_dir", tmp_path)
    initialize_database()
    initialize_product_features()


def test_product_feature_initialization_is_idempotent(tmp_path, monkeypatch):
    initialize_test_database(tmp_path, monkeypatch)
    initialize_product_features()

    departments = get_departments()
    assert len(departments) == 8
    assert any(item["slug"] == "real-estate" for item in departments)

    portfolio = get_simulated_portfolio()
    assert portfolio["mode"] == "SIMULATION_ONLY"
    assert portfolio["portfolio"]["cash_balance"] == "10000.00"

    schedules = get_mission_schedules()
    assert len(schedules) == 1
    assert schedules[0]["enabled"] == 0
    assert schedules[0]["founder_approved"] == 0
    assert schedules[0]["schedule"]["time"] == "06:00"


def test_achievement_requires_verified_founder_decision(tmp_path, monkeypatch):
    initialize_test_database(tmp_path, monkeypatch)

    proposed = post_achievement(AchievementCreate(
        title="First verified milestone",
        criteria="A completed and documented milestone",
        evidence=[{"kind": "test", "reference": "local-test"}],
    ))
    assert proposed["status"] == "proposed"
    assert proposed["awarded_at"] is None

    verified = decide_achievement(proposed["id"], AchievementDecision(
        decision="verified", note="Evidence reviewed",
    ))
    assert verified["status"] == "verified"
    assert verified["awarded_at"] is not None
    assert get_achievements(status="verified")[0]["id"] == proposed["id"]


def test_finance_records_are_simulation_only(tmp_path, monkeypatch):
    initialize_test_database(tmp_path, monkeypatch)

    result = post_simulated_transaction(SimulatedTransactionCreate(
        symbol="TEST",
        transaction_type="buy",
        quantity=Decimal("2"),
        unit_price=Decimal("15"),
        notes="Test-only simulated purchase",
    ))

    assert result["mode"] == "SIMULATION_ONLY"
    assert result["portfolio_cash_balance"] == "9970.00"
    portfolio = get_simulated_portfolio()
    assert portfolio["transactions"][0]["symbol"] == "TEST"
    assert portfolio["portfolio"]["cash_balance"] == "9970.00"


def test_simulated_sale_requires_existing_position(tmp_path, monkeypatch):
    from fastapi import HTTPException
    import pytest

    initialize_test_database(tmp_path, monkeypatch)
    with pytest.raises(HTTPException) as error:
        post_simulated_transaction(SimulatedTransactionCreate(
            symbol="MISSING",
            transaction_type="sell",
            quantity=Decimal("1"),
            unit_price=Decimal("20"),
        ))
    assert error.value.status_code == 409

    post_simulated_transaction(SimulatedTransactionCreate(
        symbol="TEST",
        transaction_type="buy",
        quantity=Decimal("2"),
        unit_price=Decimal("15"),
    ))
    sold = post_simulated_transaction(SimulatedTransactionCreate(
        symbol="TEST",
        transaction_type="sell",
        quantity=Decimal("1"),
        unit_price=Decimal("20"),
    ))
    assert sold["portfolio_cash_balance"] == "9985.00"
