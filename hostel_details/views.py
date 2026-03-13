import json
from decimal import Decimal

from django.db import transaction as db_transaction
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from django_daraja.mpesa.core import MpesaClient

from .models import (
    Branch, Room, Space, Student, Booking,
    WalletBalance, Transaction, Announcement, ContactEnquiry, MpesaPayment,
)
from .forms import (
    StudentRegistrationForm, StudentLoginForm,
    BookingForm, ContactForm, MpesaSTKPushForm,
)


# ──────────────────────────────────────────────
# HELPER
# ──────────────────────────────────────────────

def _get_student(request) -> Student:
    """
    Safe helper — returns the logged-in Student instance.

    Because AUTH_USER_MODEL = 'hostel_details.Student', request.user IS
    already a Student instance when the user is authenticated.  This helper
    just makes the cast explicit and raises a clear error if something is wrong.
    """
    if not isinstance(request.user, Student):
        # Should never happen once AUTH_USER_MODEL is set correctly in settings.py
        raise ValueError(
            f"request.user is {type(request.user)} not Student. "
            "Check AUTH_USER_MODEL = 'hostel_details.Student' in settings.py"
        )
    return request.user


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

    spaces_by_category = {}
    for space in all_spaces:
        spaces_by_category.setdefault(space.category, []).append(space)

    context = {
        'spaces_by_category': spaces_by_category,
        'categories': Space.SPACE_CATEGORY_CHOICES,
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
    """Location page — grouped by county/region, with filter support."""
    county = request.GET.get('county', 'all')

    branches_qs = Branch.objects.filter(is_active=True).order_by('county', 'name')
    if county != 'all':
        branches_qs = branches_qs.filter(county=county)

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

            # ✅ FIX: only assign student if user is an authenticated Student instance
            if request.user.is_authenticated and isinstance(request.user, Student):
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
    Combined Sign In / Register page (tab-based sign_in.html template).
    GET  → render the page with empty forms
    POST → handle sign-in OR registration depending on the 'action' hidden field
    """
    if request.user.is_authenticated:
        return redirect('account')

    login_form = StudentLoginForm()
    reg_form   = StudentRegistrationForm()
    active_tab = 'signin'

    if request.method == 'POST':
        action = request.POST.get('action', 'signin')

        if action == 'signin':
            login_form = StudentLoginForm(request.POST)
            if login_form.is_valid():
                admission_number = login_form.cleaned_data['admission_number']
                password         = login_form.cleaned_data['password']
                user = authenticate(request, admission_number=admission_number, password=password)
                if user is not None:
                    login(request, user)
                    next_url = request.GET.get('next', 'account')
                    return redirect(next_url)
                else:
                    login_form.add_error(None, "Invalid admission number or password.")
            active_tab = 'signin'

        elif action == 'register':
            reg_form = StudentRegistrationForm(request.POST)
            if reg_form.is_valid():
                user = reg_form.save()
                login(request, user)
                messages.success(request, "Account created and signed in successfully!")
                return redirect('account')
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
    Student dashboard.
    Shows: room info, balance, bookings, transactions, announcements.

    ✅ FIX: request.user IS the Student instance (because AUTH_USER_MODEL =
    'hostel_details.Student').  We use _get_student() to make this explicit
    and catch misconfiguration early.
    """
    student = _get_student(request)  # ✅ correct Student instance

    # Wallet — create one if this is the student's first visit
    wallet, _ = WalletBalance.objects.get_or_create(student=student)

    # Latest bookings (up to 5)
    bookings = student.bookings.select_related('room__branch').order_by('-created_at')[:5]

    # Active / current booking
    current_booking = (
        student.bookings
        .filter(status__in=['confirmed', 'checked_in'])
        .select_related('room__branch')
        .first()
    )

    # Latest transactions
    transactions = student.transactions.order_by('-created_at')[:10]

    # Announcements — branch-specific + global (branch=None)
    branch_announcements = (
        Announcement.objects.filter(branch=student.branch)
        if student.branch else Announcement.objects.none()
    )
    global_announcements = Announcement.objects.filter(branch__isnull=True)
    announcements = (branch_announcements | global_announcements).order_by(
        '-is_pinned', '-created_at'
    )[:5]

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
    student  = _get_student(request)  # ✅
    bookings = student.bookings.select_related('room__branch').all()
    return render(request, 'account_bookings.html', {'bookings': bookings})


@login_required(login_url='sign_in')
def account_transactions(request):
    """Full transaction history for the logged-in student."""
    student      = _get_student(request)  # ✅
    transactions = student.transactions.all()
    wallet, _    = WalletBalance.objects.get_or_create(student=student)  # ✅
    return render(request, 'account_transactions.html', {
        'transactions': transactions,
        'wallet':       wallet,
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


@require_POST
def mpesa_stk_push(request):
    """Initiate M-Pesa STK push for wallet top-up or booking payment."""
    if not request.user.is_authenticated or not isinstance(request.user, Student):
        return JsonResponse({'ok': False, 'message': 'Authentication required.'}, status=401)

    student = _get_student(request)
    form = MpesaSTKPushForm(request.POST)

    if not form.is_valid():
        # Flatten form errors into a readable message
        error_messages = []
        for field, errors in form.errors.items():
            for error in errors:
                error_messages.append(error)
        message = ' | '.join(error_messages) if error_messages else 'Invalid form data.'
        return JsonResponse({'ok': False, 'message': message}, status=400)

    booking = None
    booking_id = form.cleaned_data.get('booking_id')
    if booking_id:
        booking = Booking.objects.filter(pk=booking_id, student=student).first()

    amount = int(form.cleaned_data['amount'])
    phone_number = form.cleaned_data['phone_number']
    account_reference = (f"PLX{student.id}{booking_id or ''}")[:12]
    transaction_desc = 'Wallet Topup' if not booking else 'Booking Pay'
    callback_base_url = getattr(settings, 'MPESA_CALLBACK_BASE_URL', '').strip()
    if callback_base_url:
        callback_url = f"{callback_base_url.rstrip('/')}{reverse('mpesa_callback')}"
    else:
        callback_url = request.build_absolute_uri(reverse('mpesa_callback'))

    print(f"[DEBUG] MPESA_CALLBACK_BASE_URL setting: {callback_base_url}")
    print(f"[DEBUG] Final callback_url: {callback_url}")

    try:
        cl = MpesaClient()
        response = cl.stk_push(
            phone_number,
            amount,
            account_reference,
            transaction_desc,
            callback_url,
        )

        response_json = response.json()
        response_code = response_json.get('ResponseCode')
        if str(response_code) != '0':
            return JsonResponse({
                'ok': False,
                'message': response_json.get('errorMessage') or response_json.get('ResponseDescription') or 'Unable to initiate STK push.',
                'response': response_json,
            }, status=400)

        MpesaPayment.objects.create(
            student=student,
            booking=booking,
            phone_number=phone_number,
            amount=Decimal(amount),
            reference_type='booking_payment' if booking else 'wallet_topup',
            merchant_request_id=response.merchant_request_id,
            checkout_request_id=response.checkout_request_id,
            raw_response=response_json,
        )

        return JsonResponse({
            'ok': True,
            'message': 'STK push sent. Enter your M-Pesa PIN on your phone to complete payment.',
            'checkout_request_id': response.checkout_request_id,
        })
    except Exception as exc:
        return JsonResponse({'ok': False, 'message': str(exc)}, status=500)


def mpesa_payment_status(request):
    """Return the status of a previously initiated STK push."""
    if not request.user.is_authenticated or not isinstance(request.user, Student):
        return JsonResponse({'ok': False, 'message': 'Authentication required.'}, status=401)

    student = _get_student(request)
    checkout_request_id = request.GET.get('checkout_request_id', '').strip()
    if not checkout_request_id:
        return JsonResponse({'ok': False, 'message': 'checkout_request_id is required'}, status=400)

    payment = MpesaPayment.objects.filter(
        checkout_request_id=checkout_request_id,
        student=student,
    ).first()
    if not payment:
        return JsonResponse({'ok': False, 'message': 'Payment not found'}, status=404)

    return JsonResponse({
        'ok': True,
        'status': payment.status,
        'result_code': payment.result_code,
        'result_desc': payment.result_desc,
        'receipt': payment.mpesa_receipt_number,
        'amount': str(payment.amount),
        'reference_type': payment.reference_type,
        'booking_id': payment.booking_id,
    })


@csrf_exempt
@require_POST
def mpesa_callback(request):
    """Receive and process Daraja STK callback notifications."""
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Invalid JSON payload'}, status=400)

    try:
        callback_data = MpesaClient().parse_stk_result(json.dumps(payload))
    except Exception:
        return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Malformed callback payload'}, status=400)
    checkout_request_id = callback_data.get('CheckoutRequestID')

    if not checkout_request_id:
        return JsonResponse({'ResultCode': 1, 'ResultDesc': 'CheckoutRequestID missing'}, status=400)

    payment = MpesaPayment.objects.select_related('student', 'booking').filter(
        checkout_request_id=checkout_request_id
    ).first()
    if not payment:
        return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})

    result_code = int(callback_data.get('ResultCode', 1))
    payment.result_code = result_code
    payment.result_desc = callback_data.get('ResultDesc', '')
    payment.mpesa_receipt_number = callback_data.get('MpesaReceiptNumber', '')
    payment.raw_callback = payload

    if result_code == 0 and payment.status != 'success':
        with db_transaction.atomic():
            payment.status = 'success'
            payment.save(update_fields=[
                'status', 'result_code', 'result_desc', 'mpesa_receipt_number', 'raw_callback', 'updated_at'
            ])

            reference = payment.mpesa_receipt_number or payment.checkout_request_id
            if payment.reference_type == 'wallet_topup':
                wallet, _ = WalletBalance.objects.select_for_update().get_or_create(student=payment.student)
                wallet.balance = Decimal(wallet.balance) + Decimal(payment.amount)
                wallet.save(update_fields=['balance', 'updated_at'])

                if not Transaction.objects.filter(reference=reference, transaction_type='credit').exists():
                    Transaction.objects.create(
                        student=payment.student,
                        transaction_type='credit',
                        amount=payment.amount,
                        description='M-Pesa wallet top up',
                        reference=reference,
                    )
            elif payment.reference_type == 'booking_payment' and payment.booking:
                if payment.booking.status == 'pending':
                    payment.booking.status = 'confirmed'
                    payment.booking.save(update_fields=['status', 'updated_at'])

                if not Transaction.objects.filter(reference=reference, transaction_type='debit').exists():
                    Transaction.objects.create(
                        student=payment.student,
                        transaction_type='debit',
                        amount=payment.amount,
                        description=f'Booking payment #{payment.booking_id}',
                        reference=reference,
                    )
    else:
        payment.status = 'failed'
        payment.save(update_fields=[
            'status', 'result_code', 'result_desc', 'mpesa_receipt_number', 'raw_callback', 'updated_at'
        ])

    return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})