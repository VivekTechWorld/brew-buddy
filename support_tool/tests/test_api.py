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


def test_pages_say_who_they_are_for(client, data):
    assert "Internal tool, support team only" in client.get("/tickets/").content.decode()
    chat = client.get("/chat/").content.decode()
    assert "Customer view" in chat and "Internal tool" not in chat


def test_unexpected_api_error_is_json_not_html(client, data, monkeypatch):
    from tickets import services

    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(services, "send_reply", boom)
    r = client.post("/api/v1/tickets/T501/reply", {"final_text": "hi"}, format="json")
    assert r.status_code == 500 and r["Content-Type"] == "application/json"
    assert "RuntimeError" in r.json()["detail"]


def test_tickets_page_reads_json_safely(client, data):
    html = client.get("/tickets/").content.decode()
    assert "async function readJson" in html and "await res.json()" not in html.split("function readJson")[1]


def test_ticket_page_buttons_point_at_working_endpoints(client, data):
    """Regression: the Send button used to call /tickets/<id>/send, which doesn't exist (404)."""
    import re
    html = client.get("/tickets/").content.decode()
    urls = re.findall(r'data-url="([^"]+)"', html)
    assert "/api/v1/tickets/T501/reply" in urls and "/api/v1/tickets/T501/polish" in urls
    send_url = next(u for u in urls if u.endswith("/reply"))
    res = client.post(send_url, {"final_text": "Hi, it's packed!", "used_ai": False}, format="json")
    assert res.status_code == 201
