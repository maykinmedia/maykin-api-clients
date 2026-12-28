import msgspec
import pytest
from dateutil.relativedelta import relativedelta

from maykin_api_clients.core.transforms import dec_hook, enc_hook


@pytest.mark.parametrize(
    "duration",
    [
        "P0D",
        "-P1Y2M",
        "P2W",
        "PT12H30M",
    ],
)
def test_transforms_support_durations(duration: str):
    delta = msgspec.convert(duration, type=relativedelta, dec_hook=dec_hook)
    assert isinstance(delta, relativedelta)

    duration_str = msgspec.to_builtins(delta, enc_hook=enc_hook)
    assert isinstance(duration_str, str)
