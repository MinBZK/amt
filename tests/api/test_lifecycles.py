import pytest
from amt.api.lifecycles import Lifecycles


@pytest.mark.parametrize("language", ["en", "nl"])
def test_lifecycle_labels_contain_no_html(language: str):
    # labels are rendered escaped, an HTML entity would show up literally
    for lifecycle in Lifecycles:
        display_value = lifecycle.localize(language).display_value
        assert "&" not in display_value
        assert "<" not in display_value


def test_lifecycle_label_keeps_zero_width_space():
    assert Lifecycles.ORGANIZATIONAL_RESPONSIBILITIES.localize("nl").display_value == "Organisatie​verantwoordelijkheden"
