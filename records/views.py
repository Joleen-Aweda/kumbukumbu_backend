from rest_framework import viewsets
from .models import Payment, Transaction, Person
from .serializers import PaymentSerializer, TransactionSerializer, PersonSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Sum
from .models import Transaction
from datetime import date
from rest_framework import generics
import openpyxl
from django.http import HttpResponse



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def monthly_summary(request, org_id, year, month):
    # Filter transactions for this org, user, month
    transactions = Transaction.objects.filter(
        organization__id=org_id,
        organization__owner=request.user,
        date__year=year,
        date__month=month
    )

    # Calculate income, expense, profit
    income = transactions.filter(transaction_type='income').aggregate(total=Sum('amount'))['total'] or 0
    expense = transactions.filter(transaction_type='expense').aggregate(total=Sum('amount'))['total'] or 0
    profit = income - expense

    # Find unpaid transactions (debts)
    unpaid_transactions = transactions.filter(transaction_type='income', is_paid=False)
    debts = []
    for t in unpaid_transactions:
        debts.append({
            "person": t.person.name if t.person else "Unknown",
            "amount_owed": t.amount,
            "description": t.description,
            "date": t.date
        })

    return Response({
        "year": year,
        "month": month,
        "income": income,
        "expense": expense,
        "profit": profit,
        "debts": debts
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_transaction_paid(request, transaction_id):
    try:
        # Get transaction that belongs to current user
        transaction = Transaction.objects.get(
            id=transaction_id,
            organization__owner=request.user
        )
    except Transaction.DoesNotExist:
        return Response({"error": "Transaction not found."}, status=404)

    # Mark as paid
    transaction.is_paid = True
    transaction.save()

    return Response({
        "message": "Transaction marked as paid.",
        "transaction_id": transaction.id,
        "person": transaction.person.name if transaction.person else None,
        "amount": float(transaction.amount),
        "is_paid": transaction.is_paid
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_debts(request, org_id):
    # Filter unpaid transactions for this organization and current user
    debts = Transaction.objects.filter(
        organization__id=org_id,
        organization__owner=request.user,
        transaction_type='income',
        is_paid=False
    )

    # Prepare response
    data = []
    for t in debts:
        data.append({
            "transaction_id": t.id,
            "person": t.person.name if t.person else "Unknown",
            "amount_owed": float(t.amount),
            "description": t.description,
            "date": t.date
        })
    return Response({
        "organization_id": org_id,
        "total_debts": len(data),
        "debts": data
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def person_debts(request, org_id):
    persons = Person.objects.filter(
        organization_id=org_id,
        organization__owner=request.user
    )

    result = []

    for person in persons:
        transactions = Transaction.objects.filter(
            organization_id=org_id,
            person=person,
            transaction_type=Transaction.INCOME
        )

        total_owed = 0

        for t in transactions:
            total_owed += t.balance

        if total_owed > 0:
            result.append({
                "person_id": person.id,
                "name": person.name,
                "phone": person.phone,
                "amount_owed": total_owed
            })

    return Response({
        "organization_id": org_id,
        "total_debtors": len(result),
        "debtors": result
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def aging_report(request, org_id):
    today = date.today()

    buckets = {
        "0_30": 0,
        "31_60": 0,
        "61_90": 0,
        "90_plus": 0,
    }

    transactions = Transaction.objects.filter(
        organization_id=org_id,
        organization__owner=request.user,
        transaction_type=Transaction.INCOME
    )

    for t in transactions:
        balance = t.balance
        if balance <= 0:
            continue

        days_old = (today - t.date).days

        if days_old <= 30:
            buckets["0_30"] += balance
        elif days_old <= 60:
            buckets["31_60"] += balance
        elif days_old <= 90:
            buckets["61_90"] += balance
        else:
            buckets["90_plus"] += balance

    return Response({
        "organization_id": org_id,
        "aging": buckets
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_summary(request, org_id):
    transactions = Transaction.objects.filter(
        organization_id=org_id,
        organization__owner=request.user
    )

    income = transactions.filter(
        transaction_type=Transaction.INCOME
    ).aggregate(total=Sum("amount"))["total"] or 0

    expense = transactions.filter(
        transaction_type=Transaction.EXPENSE
    ).aggregate(total=Sum("amount"))["total"] or 0

    total_paid = sum(
        t.total_paid for t in transactions if t.transaction_type == Transaction.INCOME
    )

    debt = income - total_paid

    return Response({
        "income": income,
        "expense": expense,
        "profit": income - expense,
        "total_paid": total_paid,
        "outstanding_debt": debt,
        "collection_rate": round((total_paid / income) * 100, 2) if income else 0
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def export_transactions_excel(request, org_id):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Transactions"

    ws.append([
        "Date", "Type", "Person", "Amount",
        "Paid", "Balance", "Payment Method"
    ])

    transactions = Transaction.objects.filter(
        organization_id=org_id,
        organization__owner=request.user
    )

    for t in transactions:
        ws.append([
            t.date,
            t.transaction_type,
            t.person.name if t.person else "",
            float(t.amount),
            float(t.total_paid),
            float(t.balance),
            t.payment_method
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = "attachment; filename=transactions.xlsx"
    wb.save(response)
    return response


class OrganizationOwnedQuerySetMixin:
    def get_queryset(self):
        return super().get_queryset().filter(
            organization__owner=self.request.user
        )


class PersonViewSet(OrganizationOwnedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = PersonSerializer
    queryset = Person.objects.all()

    def get_queryset(self):
        return Person.objects.filter(
            organization__owner=self.request.user
        )


class TransactionViewSet(OrganizationOwnedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    queryset = Transaction.objects.all()

    def get_queryset(self):
        return Transaction.objects.filter(
            organization__owner=self.request.user
        )

class PaymentViewSet(OrganizationOwnedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    queryset = Payment.objects.all()


    def perform_create(self, serializer):
        payment = serializer.save()
        transaction = payment.transaction

        # Optional: force consistency
        if transaction.balance <= 0:
            transaction.is_paid = True
            transaction.save()
