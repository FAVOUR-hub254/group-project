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
from django.contrib import admin
from django.urls import path
from . import views



urlpatterns = [
    path('admin/', admin.site.urls),
    path('about/', views.about, name='about'),
    path('home/', views.home, name='home'),
    path('rooms/', views.rooms, name='rooms'),
    path('spaces/', views.spaces, name='spaces'),
    path('location/', views.location, name='location'),
    path('contact/', views.contact, name='contact'),
    path('account_preview/', views.account_preview, name='account_preview'),
    path('after_reg/', views.after_reg, name='after_reg'),
    path('book_a_bed/', views.book_a_bed, name='book_a_bed'),
    path('sign_in/', views.sign_in, name='sign_in'),
]
