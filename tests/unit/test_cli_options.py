import pytest

from fieldvoice.__main__ import main


@pytest.mark.parametrize(
    "options",
    [
        ["--text", "test", "--demo"],
        ["--wav", "a.wav", "--text", "test"],
        ["--doctor", "--demo"],
        ["--doctor", "--output", "unused"],
        ["--compare-audio", "a.wav", "--text", "ignored"],
        ["--tts-demo", "--instant"],
        ["--translations", "a.json"],
    ],
)
def test_conflicting_options_fail_before_creating_session(monkeypatch, options):
    monkeypatch.setattr("sys.argv", ["fieldvoice", *options])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
