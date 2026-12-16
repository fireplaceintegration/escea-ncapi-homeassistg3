from pathlib import Path

import pytest

# pytest-homeassistant-custom-component ships its own empty "custom_components"
# package which would hide ours; add our folder to its search path.
import custom_components

_OURS = str(Path(__file__).parent.parent / "custom_components")
if _OURS not in custom_components.__path__:
    custom_components.__path__.append(_OURS)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def expected_lingering_timers() -> bool:
    # The coordinator's refresh debouncer may leave a timer behind in tests.
    return True
