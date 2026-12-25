import pytest
from mani_trader.config import Settings

def test_default_config_is_valid():
    assert Settings().validate().paper_mode is True

def test_live_mode_is_rejected():
    with pytest.raises(ValueError):
        Settings(paper_mode=False).validate()
