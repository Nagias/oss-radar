"""Migration `rising/0007`: điền số tăng 14 ngày cho dòng đã xác minh từ chuỗi 30 ngày đã lưu."""

import importlib

import pytest
from django.apps import apps

from features.rising.models import RisingCheck
from features.rising.tests.conftest import make_check, make_run

pytestmark = pytest.mark.django_db

backfill = importlib.import_module("features.rising.migrations.0007_risingcheck_gain_14d")


def test_backfill_sums_the_last_fourteen_days_of_verified_rows() -> None:
    run = make_run()
    verified = make_check(run, 1, stars=500, gain_7d=70)
    RisingCheck.objects.filter(pk=verified.pk).update(series=list(range(1, 31)), gain_14d=None)
    estimate = make_check(run, 2, stars=300, gain_7d=40, source=RisingCheck.Source.SNAPSHOT)

    backfill.fill_gain_14d(apps, None)

    verified.refresh_from_db()
    estimate.refresh_from_db()
    assert verified.gain_14d == sum(range(17, 31))
    assert estimate.gain_14d is None  # ước lượng không có chuỗi theo ngày


def test_backfill_leaves_rows_with_a_short_series_empty() -> None:
    # Dòng hỏng (chuỗi thiếu ngày) thì để trống, không đoán.
    run = make_run()
    broken = make_check(run, 1, stars=500, gain_7d=70)
    RisingCheck.objects.filter(pk=broken.pk).update(series=[5] * 10, gain_14d=None)

    backfill.fill_gain_14d(apps, None)

    broken.refresh_from_db()
    assert broken.gain_14d is None
