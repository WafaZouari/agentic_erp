import pytest

from app import db
from app.services import stock_service, transfer_service as ts


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_FILE", tmp_path / "test.db")


def draft(quantity=10):
    return ts.draft_transfer("clerk", product_id="P-100", source="Tunis",
                             destination="Sfax", quantity=quantity)


def test_draft_does_not_move_stock():
    draft()
    assert stock_service.get_stock("P-100").quantity == 50
    assert len(stock_service.get_locations("P-100")) == 1


@pytest.mark.parametrize("role,confirmed", [("clerk", True), ("manager", False)])
def test_commit_refused(role, confirmed):
    with pytest.raises(PermissionError):
        ts.commit_transfer(role, draft()["transfer_id"], confirmed)


def test_commit_moves_stock_once():
    tid = draft()["transfer_id"]
    ts.commit_transfer("manager", tid, True)
    assert [i.quantity for i in stock_service.get_locations("P-100")] == [10, 40]
    with pytest.raises(ValueError):
        ts.commit_transfer("manager", tid, True)


def test_cannot_transfer_more_than_available():
    with pytest.raises(ValueError):
        draft(43)


def test_pending_transfers_are_visible_until_committed():
    transfer = draft()
    assert ts.list_pending_transfers() == [{
        **transfer,
        "status": "draft",
    }]
    ts.commit_transfer("manager", transfer["transfer_id"], True)
    assert ts.list_pending_transfers() == []
