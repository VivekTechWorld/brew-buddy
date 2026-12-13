import pytest
from rest_framework.test import APIClient


@pytest.fixture
def client():
    return APIClient()


def test_search_by_awb(client, data):
    res = client.get("/api/v1/orders/search", {"q": "DL883201"})
    assert res.status_code == 200
    body = res.json()
    assert body["match_type"] == "awb" and body["customer"]["name"] == "Asha R"
    assert [o["order_id"] for o in body["orders"]] == ["DB10233", "DB10231"]
    assert [o["stuck"] for o in body["orders"]] == [False, True]


def test_search_errors(client, data):
    assert client.get("/api/v1/orders/search", {"q": "hello"}).status_code == 400
    assert client.get("/api/v1/orders/search", {"q": "DB99999"}).status_code == 404


def test_open_tickets(client, data):
    body = client.get("/api/v1/tickets/open").json()
    assert [t["ticket_id"] for t in body] == ["T501", "T502", "T503", "T505"]
    assert body[0]["latest_order"] == {"order_id": "DB10233", "status": "packed"}


def test_flags(client, data):
    stuck = client.get("/api/v1/flags/stuck-shipments").json()
    assert [o["order_id"] for o in stuck] == ["DB10231"]
    repeat = client.get("/api/v1/flags/repeat-customers").json()
    assert repeat[0]["customer"]["phone"] == "9876500011" and repeat[0]["open_tickets"] == 2


def test_reply_then_ticket_is_no_longer_open(client, data):
    res = client.post("/api/v1/tickets/T501/reply", {"final_text": "Hi Asha, packed!"},
                      format="json")
    assert res.status_code == 201
    assert client.post("/api/v1/tickets/T501/reply", {"final_text": "again"},
                       format="json").status_code == 404


def test_reply_requires_text(client, data):
    assert client.post("/api/v1/tickets/T501/reply", {"final_text": ""},
                       format="json").status_code == 400


@pytest.mark.parametrize("url", ["/", "/?q=9876500011", "/tickets/", "/flags/", "/chat/", "/api/docs/",
                                 "/api/schema/"])
def test_pages_render(client, data, url):
    assert client.get(url).status_code == 200


def test_nav_shows_live_counts(client, data):
    html = client.get("/flags/").content.decode()
    assert '<span class="count">4</span>' in html          # open tickets
    assert '<span class="count red">2</span>' in html      # 1 stuck order + 1 repeat customer
