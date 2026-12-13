
from django.urls import path

from .views import (
    DashboardStatsView,
    DashboardRevenueView,
    DashboardOrdersView,
    CustomerStatsView,
    RecentOrdersView,
    DailySalesAnalyticsView,
)

urlpatterns = [
    path(
        "dashboard/stats",
        DashboardStatsView.as_view(),
        name="dashboard-stats"
    ),
    path(
        "dashboard/revenue",
        DashboardRevenueView.as_view(),
        name="dashboard-revenue"
    ),
    path(
        "dashboard/orders",
        DashboardOrdersView.as_view(),
        name="dashboard-orders"
    ),
    path(
        "dashboard/customer/stats",
        CustomerStatsView.as_view(),
        name="dashboard-customer-stats"
    ),
    path(
        "dashboard/recent/orders",
        RecentOrdersView.as_view(),
        name="dashboard-recent-orders"
    ),
    path(
        "analytics/daily/sales",
        DailySalesAnalyticsView.as_view(),
        name="analytics-daily-sales"
    ),
]
