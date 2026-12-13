import pytest

from brewbuddy.intents import detect


@pytest.mark.parametrize("q", [
    "My order hasn't arrived.",
    "where is my order??",
    "Can you check DB10231 please",
    "I want to track my parcel",
    "mera order kab aayega?",
    "order abhi tak nahi aaya",
])
def test_order_status_detected(q):
    assert detect(q).is_order_status


@pytest.mark.parametrize("q", [
    # Angry complaint that mentions ordering but is NOT an order-status question.
    "Your hazelnut cold brew tasted sour and one bottle was leaking!!! Absolutely disgusting, "
    "I'm never ordering from you again.",
    "How do I cancel my order?",          # answered from KB (kb-017), not a handover
    "Is there any discount code I can use right now?",
    "How long does the cold brew last after opening?",
])
def test_not_order_status(q):
    assert not detect(q).is_order_status


@pytest.mark.parametrize("q", [
    "Is it okay to drink coffee during pregnancy?",
    "I have a heart condition and take BP medicine.",
    "Can diabetics drink cold brew?",
    "garbh mein coffee pee sakte hain?",
])
def test_medical_detected(q):
    assert detect(q).is_medical


def test_bp_does_not_match_inside_words():
    assert not detect("What is the bpm of your ad music?").is_medical


@pytest.mark.parametrize("q", [
    "cold brew kitne din chalega fridge mein?",
    "instant coffee ke ek cup mein kitna caffeine hota hai?",
    "shipping charges kitne lagte hain?",
    "bottle kholne ke baad kitne din tak pee sakte hain?",
])
def test_hinglish_detected(q):
    assert detect(q).is_hinglish


@pytest.mark.parametrize("q", [
    "Can I heat up the cold brew?",
    "Is cash on delivery available?",
    "I'm diabetic, is the hazelnut cold brew okay for me?",
    "How do I make cold brew at home?",
])
def test_english_not_hinglish(q):
    assert not detect(q).is_hinglish


def test_angry_detected():
    assert detect("Worst service ever!!").is_angry
    assert not detect("How do I make cold brew at home?").is_angry
