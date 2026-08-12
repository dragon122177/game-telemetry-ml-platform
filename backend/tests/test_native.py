import pytest
from astra_arena import native


def test_native_statistics_and_hash_are_stable() -> None:
    result = native.window_stats([2, 4, 4, 4, 5, 5, 7, 9])
    assert result.mean == pytest.approx(5)
    assert result.variance == pytest.approx(32 / 7)
    assert result.minimum == 2 and result.maximum == 9
    assert native.feature_hash("astra") == native.feature_hash("astra")
    assert isinstance(native.native_acceleration_enabled(), bool)


def test_python_fallback_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(native, "_native", None)
    assert native.window_stats([1, 2, 3]).variance == 1
    assert native.feature_hash("astra") == 11357428159637975486
    with pytest.raises(ValueError, match="empty"):
        native.window_stats([])
    with pytest.raises(ValueError, match="finite"):
        native.window_stats([float("nan")])
