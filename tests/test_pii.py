import pytest

from common.pii import mask_phone, redact


def test_masks_middle_digits():
    assert mask_phone("9876500011") == "98765***11"


def test_handles_formatting():
    assert mask_phone("+91 98765 00011") == "91987*****11"


def test_short_values_fully_masked():
    assert mask_phone("123") == "****"


@pytest.mark.parametrize("text, expected", [
    ("call me on 9876500011", "call me on [phone]"),
    ("+91 98765 00011 please", "[phone] please"),
    ("AWB dl883201 not moving", "AWB [awb] not moving"),
    ("deliver to 560034", "deliver to [pincode]"),
    ("mail a@b.com", "mail [email]"),
    ("order DB10231, 200 ml, 12-16 hours", "order DB10231, 200 ml, 12-16 hours"),  # kept
])
def test_redact(text, expected):
    assert redact(text) == expected
