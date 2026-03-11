from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.utils import timezone
from itertools import groupby

from .models import (
    Branch, Room, Space, Student, Booking,
    WalletBalance, Transaction, Announcement, ContactEnquiry,
)
from .forms import (
    StudentRegistrationForm, StudentLoginForm,
    BookingForm, ContactForm,
)


# ──────────────────────────────────────────────
# PUBLIC PAGES
# ──────────────────────────────────────────────

def home(request):
    """Landing page — show headline stats and featured rooms."""
    featured_rooms = Room.objects.filter(
        badge__in=['best', 'popular'], is_available=True
    ).select_related('branch')[:3]

    context = {
        'featured_rooms': featured_rooms,
        'branch_count': Branch.objects.filter(is_active=True).count(),
    }
    return render(request, 'home.html', context)


def about(request):
    """About / Our Story page."""
    return render(request, 'about.html')


def spaces(request):
    """
    Spaces & Facilities page.
    Groups spaces by category so the template can render each section.
    """
    all_spaces = (
        Space.objects
        .filter(branch__is_active=True)
        .select_related('branch')
        .order_by('category', 'name')
    )

    # Build a dict  {category_key: [space, ...]}
    spaces_by_category = {}
    for space in all_spaces:
        spaces_by_category.setdefault(space.category, []).append(space)

    context = {
        'spaces_by_category': spaces_by_category,
        'categories': Space.SPACE_CATEGORY_CHOICES if hasattr(Space, 'SPACE_CATEGORY_CHOICES') else [],
    }
    return render(request, 'spaces.html', context)


def rooms(request):
    """
    Rooms page — shows all room types, pricing table, comparison table
    and the booking/availability enquiry form.
    """
    all_rooms = Room.objects.filter(is_available=True).select_related('branch')

    context = {
        'rooms': all_rooms,
        'booking_form': BookingForm(),
    }
    return render(request, 'rooms.html', context)


def location(request):
    """
    Location page — grouped by county/region, with filter support.
    """
    county = request.GET.get('county', 'all')

    branches_qs = Branch.objects.filter(is_active=True).order_by('county', 'name')
    if county != 'all':
        branches_qs = branches_qs.filter(county=county)

    # Group branches by county for the region blocks
    branches_by_county = {}
    for branch in branches_qs:
        branches_by_county.setdefault(branch.county, []).append(branch)

    context = {
        'branches_by_county': branches_by_county,
        'county_choices': Branch._meta.get_field('county').choices,
        'selected_county': county,
        'total_branches': Branch.objects.filter(is_active=True).count(),
    }
    return render(request, 'location.html', context)


def contact(request):
    """Contact page — renders and handles the enquiry form."""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thanks! We'll be in touch soon.")
            return redirect('contact')
    else:
        form = ContactForm()

    return render(request, 'contact.html', {'form': form})


# ──────────────────────────────────────────────
# BOOKING (public — no login required to enquire)
# ──────────────────────────────────────────────

def book_a_bed(request):
    """Booking / availability check page."""
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            if request.user.is_authenticated:
                booking.student = request.user
            booking.status = 'pending'
            booking.save()
            messages.success(request, "Your booking request has been received! We'll confirm by email.")
            return redirect('rooms')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = BookingForm()

    rooms_qs = Room.objects.filter(is_available=True).select_related('branch')
    return render(request, 'book_a_bed.html', {'form': form, 'rooms': rooms_qs})


# ──────────────────────────────────────────────
# AUTH
# ──────────────────────────────────────────────

def sign_in(request):
    """
    Combined Sign In / Register page (matches the tab-based sign_in.html template).
    GET  → render the page with empty forms
    POST → handle sign-in OR registration depending on the 'action' hidden field
    """
    if request.user.is_authenticated:
        return redirect('account')

    login_form = StudentLoginForm()
    reg_form   = StudentRegistrationForm()
    active_tab = 'signin'  # which tab to show on re-render

    if request.method == 'POST':
        action = request.POST.get('action', 'signin')

        if action == 'signin':
            login_form = StudentLoginForm(request.POST)
            if login_form.is_valid():
                admission_number = login_form.cleaned_data['admission_number']
                password         = login_form.cleaned_data['password']
                user = authenticate(request, admission_number=admission_number, password=password)
                if user:
                    login(request, user)
                    next_url = request.GET.get('next', 'account')
                    return redirect(next_url)
                else:
                    login_form.add_error(None, "Invalid admission number or password.")
            active_tab = 'signin'

        elif action == 'register':
            reg_form = StudentRegistrationForm(request.POST)
            if reg_form.is_valid():
                reg_form.save()
                messages.success(request, "Account created successfully!")
                return redirect('after_reg')
            active_tab = 'register'

    return render(request, 'sign_in.html', {
        'login_form': login_form,
        'reg_form':   reg_form,
        'active_tab': active_tab,
    })


def sign_out(request):
    logout(request)
    return redirect('home')


def after_reg(request):
    """Success page shown after a new student registers."""
    return render(request, 'after_reg.html')


# ──────────────────────────────────────────────
# ACCOUNT / DASHBOARD  (login required)
# ──────────────────────────────────────────────

@login_required(login_url='sign_in')
def account(request):
    """
    Student dashboard — mirrors the account_preview.html template.
    Shows: room info, balance, bookings, transactions, announcements.
    """
    student = request.user  # Student instance (custom user)

    # Wallet
    wallet, _ = WalletBalance.objects.get_or_create(student=student)

    # Latest bookings (up to 5)
    bookings = student.bookings.select_related('room__branch').order_by('-created_at')[:5]

    # Active/current booking
    current_booking = (
        student.bookings
        .filter(status__in=['confirmed', 'checked_in'])
        .select_related('room__branch')
        .first()
    )

    # Latest transactions
    transactions = student.transactions.order_by('-created_at')[:10]

    # Announcements (branch-specific + global)
    announcements = Announcement.objects.filter(
        branch__in=[student.branch] if student.branch else []
    ) | Announcement.objects.filter(branch__isnull=True)
    announcements = announcements.order_by('-is_pinned', '-created_at')[:5]

    context = {
        'student':         student,
        'wallet':          wallet,
        'bookings':        bookings,
        'current_booking': current_booking,
        'transactions':    transactions,
        'announcements':   announcements,
    }
    return render(request, 'account_preview.html', context)


@login_required(login_url='sign_in')
def account_bookings(request):
    """Full bookings list for the logged-in student."""
    bookings = request.user.bookings.select_related('room__branch').all()
    return render(request, 'account_bookings.html', {'bookings': bookings})


@login_required(login_url='sign_in')
def account_transactions(request):
    """Full transaction history for the logged-in student."""
    transactions = request.user.transactions.all()
    wallet, _    = WalletBalance.objects.get_or_create(student=request.user)
    return render(request, 'account_transactions.html', {
        'transactions': transactions,
        'wallet': wallet,
    })


# ──────────────────────────────────────────────
# AJAX helpers
# ──────────────────────────────────────────────

def check_availability(request):
    """
    AJAX endpoint — returns available rooms for given dates.
    Called by the rooms.html booking form.
    """
    check_in  = request.GET.get('check_in')
    check_out = request.GET.get('check_out')
    room_type = request.GET.get('room_type', '')

    rooms_qs = Room.objects.filter(is_available=True)
    if room_type:
        rooms_qs = rooms_qs.filter(room_type=room_type)

    # Exclude rooms with confirmed/checked-in bookings that overlap the dates
    if check_in and check_out:
        overlapping = Booking.objects.filter(
            status__in=['confirmed', 'checked_in'],
            check_in__lt=check_out,
            check_out__gt=check_in,
        ).values_list('room_id', flat=True)
        rooms_qs = rooms_qs.exclude(id__in=overlapping)

    data = [
        {
            'id':    r.id,
            'name':  r.name,
            'type':  r.get_room_type_display(),
            'price': str(r.price_per_night),
            'badge': r.badge,
        }
        for r in rooms_qs
    ]
    return JsonResponse({'available': data})
