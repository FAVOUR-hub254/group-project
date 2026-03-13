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

from django.contrib.auth import views as auth_views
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
    path('sign-up/',    views.sign_in,  name='sign_up'),
    path('sign-out/',   views.sign_out, name='sign_out'),
    path('registered/', views.after_reg, name='after_reg'),
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html'),
        name='password_reset',
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'),
        name='password_reset_complete',
    ),

    # ── Student Dashboard ─────────────────────────────────
    path('account/',              views.account,              name='account'),
    path('account/bookings/',     views.account_bookings,     name='account_bookings'),
    path('account/transactions/', views.account_transactions, name='account_transactions'),

    # ── AJAX ──────────────────────────────────────────────
    path('api/availability/', views.check_availability, name='check_availability'),
    path('api/payments/mpesa/stk-push/', views.mpesa_stk_push, name='mpesa_stk_push'),
    path('api/payments/mpesa/status/', views.mpesa_payment_status, name='mpesa_payment_status'),
    path('api/payments/mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
]
