import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).parent))

from fake_model import FakeModel  # noqa: E402
from reviews import classify, todays_queue  # noqa: E402

REVIEWS = ["Great service", "Terrible delivery, arrived broken", "Got the order", "Product is ok", "Great price"]


def test_negative_escalates():
    assert classify("Terrible delivery", FakeModel())["escalate"] is True


def test_queue_has_only_the_negative():
    assert todays_queue(REVIEWS, FakeModel()) == ["Terrible delivery, arrived broken"]


def test_one_call_per_review():
    m = FakeModel()
    todays_queue(REVIEWS, m)
    assert m.calls == len(REVIEWS)
