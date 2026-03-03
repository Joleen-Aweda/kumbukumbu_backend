from django.db import models
from django.contrib.auth.models import User

class Organization(models.Model):
    BUSINESS = 'business'
    LANDLORD = 'landlord'
    SCHOOL = 'school'

    ORG_TYPES = [
        (BUSINESS, 'Small Business'),
        (LANDLORD, 'Landlord'),
        (SCHOOL, 'School'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    org_type = models.CharField(max_length=20, choices=ORG_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
