from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)


from .views import (
    TransactionViewSet,
    PersonViewSet,
    PaymentViewSet,
    monthly_summary,
    mark_transaction_paid,
    list_debts,
    person_debts,
    aging_report,
    dashboard_summary,
    export_transactions_excel,
)

router = DefaultRouter()
router.register("transactions", TransactionViewSet, basename="transactions")
router.register("persons", PersonViewSet, basename="persons")
router.register("payments", PaymentViewSet, basename="payments")

urlpatterns = router.urls

urlpatterns += [
    # 🔐 Authentication
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    # 📊 Summaries & dashboards
    path(
        "organizations/<int:org_id>/monthly-summary/<int:year>/<int:month>/",
        monthly_summary,
        name="monthly-summary",
    ),
    path(
        "organizations/<int:org_id>/dashboard/",
        dashboard_summary,
        name="dashboard-summary",
    ),

    # 💸 Debts
    path(
        "organizations/<int:org_id>/debts/",
        list_debts,
        name="list-debts",
    ),
    path(
        "organizations/<int:org_id>/person-debts/",
        person_debts,
        name="person-debts",
    ),
    path(
        "organizations/<int:org_id>/aging-report/",
        aging_report,
        name="aging-report",
    ),

    # ✅ Actions
    path(
        "transactions/<int:transaction_id>/mark-paid/",
        mark_transaction_paid,
        name="mark-paid",
    ),

    # 📤 Exports (paid feature 👀)
    path(
        "organizations/<int:org_id>/export/excel/",
        export_transactions_excel,
        name="export-transactions-excel",
    ),
]
