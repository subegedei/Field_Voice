import pytest

from scripts.benchmark import scenario


@pytest.mark.performance
@pytest.mark.parametrize(
    "name,count,devices,managers",
    [("A", 10, 3, 1), ("B", 100, 3, 1), ("C", 100, 30, 1), ("D", 100, 30, 3)],
)
async def test_load_no_loss_order_overlap_or_leaks(name, count, devices, managers, tmp_path):
    result = await scenario(name, count, devices, managers, tmp_path)
    assert result["accepted"] == result["completed"] == count
    for key in (
        "input_loss",
        "sequence_duplicates",
        "order_violations",
        "same_device_overlaps",
        "wrong_language_or_missing_files",
        "unfinished_workers",
    ):
        assert result[key] == 0, (key, result)


@pytest.mark.performance
async def test_repeated_benchmark_uses_fresh_sessions(tmp_path):
    first = await scenario("repeat", 3, 3, 1, tmp_path)
    second = await scenario("repeat", 3, 3, 1, tmp_path)
    assert first["session_path"] != second["session_path"]
    assert first["order_violations"] == second["order_violations"] == 0
    assert first["completed"] == second["completed"] == 3
