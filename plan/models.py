
from django.db import models

class Trip(models.Model):
    destination = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    budget = models.IntegerField()
    travellers = models.IntegerField()

    def __str__(self):
        return self.destination
