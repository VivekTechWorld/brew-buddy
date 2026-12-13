from django.contrib import admin
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from assistant import api as assistant_api
from core import views
from orders import api as orders_api
from tickets import api as tickets_api

urlpatterns = [
    # Pages
    path("", views.search_page, name="search"),
    path("tickets/", views.tickets_page, name="tickets"),
    path("flags/", views.flags_page, name="flags"),
    path("chat/", views.chat_page, name="chat"),
    path("admin/", admin.site.urls),
    # API v1
    path("api/v1/orders/search", orders_api.SearchView.as_view(), name="api-search"),
    path("api/v1/flags/stuck-shipments", orders_api.StuckShipmentsView.as_view(), name="api-stuck"),
    path("api/v1/flags/repeat-customers", tickets_api.RepeatCustomersView.as_view(),
         name="api-repeat"),
    path("api/v1/tickets/open", tickets_api.OpenTicketsView.as_view(), name="api-open-tickets"),
    path("api/v1/tickets/<str:ticket_id>/polish", tickets_api.PolishView.as_view(), name="api-polish"),
    path("api/v1/tickets/<str:ticket_id>/reply", tickets_api.ReplyView.as_view(), name="api-reply"),
    path("api/v1/chat", assistant_api.AskView.as_view(), name="api-chat"),
    # API docs
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
]
