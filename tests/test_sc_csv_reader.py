import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from sc_foundation import CSVReader, DateHelper

CSV_FILE = "tests/test_csv.csv"
NEW_CSV_FILE = "tests/test_csv_new.csv"

header_config = [
    {
        "name": "Symbol",
        "type": "str",
        "match": True,
        "sort": 2,
    },
    {
        "name": "Date",
        "type": "date",
        "format": "%Y-%m-%d",
        "match": True,
        "sort": 1,
        "minimum": dt.date(2025, 7, 8),
    },
    {
        "name": "Name",
        "type": "str",
    },
    {
        "name": "Currency",
        "type": "str",
    },
    {
        "name": "Price",
        "type": "float",
        "format": ".2f",
    },
]

extra_data = [
    {
        "Symbol": "AAPL",
        "Date": dt.date(2023, 10, 1),
        "Name": "Apple Inc.",
        "Currency": "USD",
        "Price": 150.00,
    },
    {
        "Symbol": "AAPL",
        "Date": dt.date(2023, 11, 1),
        "Name": "Apple Inc.",
        "Currency": "USD",
        "Price": 155.00,
    },
]


def sum_list_values(data: list[dict]) -> float:
    """
    Helper function to sum values in a list of dict.

    Args:
        data (dict): The data to sum values from.

    Returns:
        float: The sum of all the Price keys in the list.
    """
    sum_value = 0
    for row in data:
        sum_value += row.get("Price", 0.0)
    return sum_value


def test_read_csv():
    """Test the CSVReader class reading from a CSV file."""
    # Create an instance of the CSVReader class
    try:
        csv_reader = CSVReader(CSV_FILE, header_config)
        csv_data = csv_reader.read_csv()
    except (ImportError, TypeError, ValueError) as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    else:
        assert isinstance(csv_data, list), "CSV data should be a list"
        assert len(csv_data) > 0, "CSV data should not be empty"
        assert sum_list_values(csv_data) > 147, "Sum of values in the sheet should be greater than 147"


def test_sort_csv_data():
    try:
        csv_reader = CSVReader(CSV_FILE, header_config)
        csv_data = csv_reader.read_csv()
        if not csv_data:
            print("CSV data is empty, cannot sort data.")
            sys.exit(1)
        csv_data = csv_reader.sort_csv_data(csv_data)
    except (ImportError, TypeError, ValueError) as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    else:
        assert isinstance(csv_data, list), "CSV data should be a list"
        assert len(csv_data) > 0, "CSV data should not be empty"
        sum_value = round(sum_list_values(csv_data), 0)
        assert sum_value == 771, "Sum of values in the sheet should be 771"


def test_merge_data_sets():
    try:
        csv_reader = CSVReader(CSV_FILE, header_config)
        csv_data = csv_reader.read_csv()
        if not csv_data:
            print("CSV data is empty, cannot merge with extra data.")
            sys.exit(1)
        csv_data = csv_reader.merge_data_sets(csv_data, extra_data)
    except (ImportError, TypeError, ValueError) as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    else:
        assert isinstance(csv_data, list), "CSV data should be a list"
        assert len(csv_data) > 0, "CSV data should not be empty"
        sum_value = round(sum_list_values(csv_data), 0)
        assert sum_value == 1076, "Sum of values in the sheet should be 1076"


def test_trim_csv_data():
    try:
        csv_reader = CSVReader(CSV_FILE, header_config)
        csv_data = csv_reader.read_csv()

        if not csv_data:
            print("CSV data is empty, cannot trim data.")
            sys.exit(1)
        csv_data = csv_reader.trim_csv_data(csv_data)
    except (ImportError, TypeError, ValueError) as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    else:
        assert isinstance(csv_data, list), "CSV data should be a list"
        assert len(csv_data) == 3, "CSV data should have 3 rows after trimming"
        sum_value = round(sum_list_values(csv_data), 0)
        assert sum_value == 145, "Sum of values in the sheet should be 145"


def test_write_csv():
    try:
        csv_reader = CSVReader(CSV_FILE, header_config)
        csv_data = csv_reader.read_csv()
        if not csv_data:
            print("CSV data is empty, cannot write data.")
            sys.exit(1)
        csv_data = csv_reader.merge_data_sets(csv_data, extra_data)
        csv_data = csv_reader.trim_csv_data(csv_data)
        result = csv_reader.write_csv(csv_data, NEW_CSV_FILE)
    except (ImportError, TypeError, ValueError) as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    else:
        assert result, "write_csv() shoudl return True"


# ---- Issue 23: datetimes must get the UTC offset that applied on that date ----

SYDNEY = ZoneInfo("Australia/Sydney")
usage_header_config = [
    {"name": "Date", "type": "date", "format": "%Y-%m-%d", "match": True, "sort": 1},
    {"name": "Start", "type": "datetime", "format": "%Y-%m-%d %H:%M:%S", "match": True, "sort": 2},
    {"name": "Usage", "type": "float"},
]


@pytest.fixture
def sydney_in_summer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the local zone Sydney, with get_local_timezone() stuck on the summer (AEDT) fixed offset."""
    monkeypatch.setenv("TZ", "Australia/Sydney")
    monkeypatch.setattr(DateHelper, "get_local_timezone", staticmethod(lambda: dt.timezone(dt.timedelta(hours=11))))


def _write_usage_csv(path: Path, lines: list[str]) -> Path:
    path.write_text("Date,Start,Usage\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.usefixtures("sydney_in_summer")
def test_read_csv_datetime_uses_offset_for_that_date(tmp_path: Path):
    """A winter row must be +10:00 and a summer row +11:00, regardless of the offset in force today."""
    csv_file = _write_usage_csv(tmp_path / "usage.csv", [
        "2026-09-07,2026-09-07 00:00:00,1.5",
        "2026-12-07,2026-12-07 00:00:00,2.5",
    ])
    data = CSVReader(csv_file, [dict(h) for h in usage_header_config]).read_csv()
    assert data is not None
    winter, summer = data[0]["Start"], data[1]["Start"]
    assert winter.utcoffset() == dt.timedelta(hours=10)
    assert summer.utcoffset() == dt.timedelta(hours=11)
    # Wall-clock time is untouched and conversion to UTC is correct
    assert winter.hour == 0
    assert winter.astimezone(dt.UTC) == dt.datetime(2026, 9, 6, 14, 0, tzinfo=dt.UTC)
    assert summer.astimezone(dt.UTC) == dt.datetime(2026, 12, 6, 13, 0, tzinfo=dt.UTC)
    # Comparable with a timezone-aware datetime in the real zone
    assert winter == dt.datetime(2026, 9, 7, 0, 0, tzinfo=SYDNEY)


@pytest.mark.usefixtures("sydney_in_summer")
def test_read_csv_datetime_keeps_explicit_offset(tmp_path: Path):
    """An offset written in the file (%z) is honoured, not replaced by the local zone."""
    csv_file = tmp_path / "usage.csv"
    csv_file.write_text("Start\n2026-09-07 00:00:00+0530\n", encoding="utf-8")
    config = [{"name": "Start", "type": "datetime", "format": "%Y-%m-%d %H:%M:%S%z"}]
    data = CSVReader(csv_file, config).read_csv()
    assert data is not None
    assert data[0]["Start"].utcoffset() == dt.timedelta(hours=5, minutes=30)


@pytest.mark.usefixtures("sydney_in_summer")
def test_read_csv_iso_datetime_offset_handling(tmp_path: Path):
    """ISO strings without an offset get the local zone; ISO strings with an offset keep it."""
    csv_file = tmp_path / "usage.csv"
    csv_file.write_text("Start\n2026-09-07T00:00:00\n2026-09-07T00:00:00+00:00\n", encoding="utf-8")
    data = CSVReader(csv_file, [{"name": "Start", "type": "datetime", "format": "ISO"}]).read_csv()
    assert data is not None
    assert data[0]["Start"].utcoffset() == dt.timedelta(hours=10)
    assert data[1]["Start"].utcoffset() == dt.timedelta(0)


@pytest.mark.usefixtures("sydney_in_summer")
def test_read_csv_datetime_round_trip(tmp_path: Path):
    """Reading then writing leaves the file contents unchanged."""
    lines = ["2026-09-07,2026-09-07 00:00:00,1.5", "2026-12-07,2026-12-07 00:30:00,2.5"]
    csv_file = _write_usage_csv(tmp_path / "usage.csv", lines)
    reader = CSVReader(csv_file, [dict(h) for h in usage_header_config])
    data = reader.read_csv()
    assert data is not None
    out_file = tmp_path / "out.csv"
    reader.write_csv(data, out_file)
    assert out_file.read_text(encoding="utf-8").splitlines()[1:] == lines


@pytest.mark.usefixtures("sydney_in_summer")
def test_trim_csv_data_with_real_zone_datetimes(tmp_path: Path):
    """Trimming on a datetime column compares correctly against rows carrying the real zone."""
    now = DateHelper.now(tzinfo=SYDNEY).replace(microsecond=0, tzinfo=None)
    recent = now - dt.timedelta(days=1)
    old = now - dt.timedelta(days=30)
    fmt = "%Y-%m-%d %H:%M:%S"
    csv_file = _write_usage_csv(tmp_path / "usage.csv", [
        f"{old:%Y-%m-%d},{old:{fmt}},1.0",
        f"{recent:%Y-%m-%d},{recent:{fmt}},2.0",
    ])
    config = [dict(h) for h in usage_header_config]
    config[1]["minimum"] = 7
    reader = CSVReader(csv_file, config)
    data = reader.read_csv()
    assert data is not None
    trimmed = reader.trim_csv_data(data)
    assert [row["Usage"] for row in trimmed] == [2.0]


# test_trim_csv_data()
