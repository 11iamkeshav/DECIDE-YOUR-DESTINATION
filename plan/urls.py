
from django.urls import path
from . import views

urlpatterns = [
    path('plan-trip/', views.plan_trip, name='plan_trip'),
    path('trip-success/', views.trip_success, name='trip_success'),
]
