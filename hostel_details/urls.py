"""
URL configuration for hostel_system project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.urls import path
from . import views

urlpatterns = [

    # ── Public pages ──────────────────────────────────────
    path('',            views.home,     name='home'),
    path('about/',      views.about,    name='about'),
    path('spaces/',     views.spaces,   name='spaces'),
    path('rooms/',      views.rooms,    name='rooms'),
    path('location/',   views.location, name='location'),
    path('contact/',    views.contact,  name='contact'),

    # ── Booking ───────────────────────────────────────────
    path('book-a-bed/', views.book_a_bed, name='book_a_bed'),

    # ── Auth ──────────────────────────────────────────────
    path('sign-in/',    views.sign_in,  name='sign_in'),
    path('sign-out/',   views.sign_out, name='sign_out'),
    path('registered/', views.after_reg, name='after_reg'),

    # ── Student Dashboard ─────────────────────────────────
    path('account/',              views.account,              name='account'),
    path('account/bookings/',     views.account_bookings,     name='account_bookings'),
    path('account/transactions/', views.account_transactions, name='account_transactions'),

    # ── AJAX ──────────────────────────────────────────────
    path('api/availability/', views.check_availability, name='check_availability'),
]
