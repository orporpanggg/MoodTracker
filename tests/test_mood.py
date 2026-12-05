import pytest

from moodtracker.models import Mood


def test_has_ten_moods_in_ui_order():
    assert [m.name for m in Mood] == [
        "ECSTATIC", "EXCITED", "HAPPY", "CALM", "BORED",
        "TIRED", "WORRIED", "SAD", "STRESSED", "ANGRY",
    ]


@pytest.mark.parametrize("mood", list(Mood))
def test_values_in_range_and_assets(mood):
    assert -2 <= mood.valence <= 2
    assert -2 <= mood.arousal <= 2
    assert mood.color.startswith("#") and len(mood.color) == 7
    assert mood.icon_path == f"img/moods/{mood.name.lower()}.svg"
    assert mood.label_th and mood.emoji
    assert "·" in mood.quadrant_th


@pytest.mark.parametrize("text, expected", [
    ("happy", Mood.HAPPY), ("HAPPY", Mood.HAPPY), (" Calm ", Mood.CALM), ("angry", Mood.ANGRY),
])
def test_from_string_accepts_any_case(text, expected):
    assert Mood.from_string(text) is expected


@pytest.mark.parametrize("bad", ["", "   ", "joyful", None])
def test_from_string_rejects_invalid(bad):
    with pytest.raises(ValueError):
        Mood.from_string(bad)


def test_quadrant_labels():
    assert Mood.HAPPY.quadrant_th == "บวก · พลังสูง"
    assert Mood.CALM.quadrant_th == "บวก · พลังต่ำ"
    assert Mood.TIRED.quadrant_th == "ลบ · พลังต่ำ"
    assert Mood.ANGRY.quadrant_th == "ลบ · พลังสูง"
