from rest_framework import serializers
from .models import Transaction, Person, Payment
from django.db.models import Sum

class PersonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Person
        fields = '__all__'


from rest_framework import serializers
from django.db.models import Sum
from .models import Payment, Transaction


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"

    def validate(self, data):
        request = self.context["request"]
        transaction = data["transaction"]

        # 🔐 Rule 0: Transaction must belong to current user
        if transaction.organization.owner != request.user:
            raise serializers.ValidationError(
                "You are not allowed to add payments to this transaction."
            )

        # 💰 Rule 1: Only INCOME transactions can have payments
        if transaction.transaction_type != Transaction.INCOME:
            raise serializers.ValidationError(
                "Payments can only be added to income transactions."
            )

        # 🚫 Rule 2: Prevent overpayment
        paid_so_far = transaction.payments.aggregate(
            total=Sum("amount")
        )["total"] or 0

        if paid_so_far + data["amount"] > transaction.amount:
            raise serializers.ValidationError(
                "Payment exceeds remaining balance."
            )

        return data



class TransactionSerializer(serializers.ModelSerializer):
    total_paid = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    balance = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    is_fully_paid = serializers.BooleanField(read_only=True)

    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = Transaction
        fields = "__all__"

