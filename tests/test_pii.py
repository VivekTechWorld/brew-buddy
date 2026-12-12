from common.pii import mask_phone


def test_masks_middle_digits():
    assert mask_phone("9876500011") == "98765***11"


def test_handles_formatting():
    assert mask_phone("+91 98765 00011") == "91987*****11"


def test_short_values_fully_masked():
    assert mask_phone("123") == "****"
