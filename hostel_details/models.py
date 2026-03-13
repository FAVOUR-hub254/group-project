from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


# ──────────────────────────────────────────────
# BRANCH / LOCATION
# ──────────────────────────────────────────────

COUNTY_CHOICES = [
    ('nairobi',   'Nairobi'),
    ('kiambu',    'Kiambu'),
    ('nakuru',    'Nakuru'),
    ('kisumu',    'Kisumu'),
    ('eldoret',   'Eldoret / Uasin Gishu'),
    ('tharaka',   'Tharaka Nithi'),
    ('machakos',  'Machakos'),
    ('mombasa',   'Mombasa'),
    ('malindi',   'Malindi / Kilifi'),
    ('kirinyaga', 'Kirinyaga'),
]

BRANCH_BADGE_CHOICES = [
    ('flagship', 'Flagship'),
    ('open',     'Open Now'),
    ('new',      'New'),
    ('',         'None'),
]


class Branch(models.Model):
    """A PodLux physical location / hostel branch."""
    name        = models.CharField(max_length=120)
    county      = models.CharField(max_length=40, choices=COUNTY_CHOICES)
    address     = models.CharField(max_length=255)
    phone       = models.CharField(max_length=20, blank=True)
    badge       = models.CharField(max_length=20, choices=BRANCH_BADGE_CHOICES, blank=True)
    total_beds  = models.PositiveIntegerField(default=0)

    has_pool        = models.BooleanField(default=False)
    has_gym         = models.BooleanField(default=False)
    has_cinema      = models.BooleanField(default=False)
    has_cafe        = models.BooleanField(default=False)
    has_game_zone   = models.BooleanField(default=False)
    has_parking     = models.BooleanField(default=False)
    has_garden      = models.BooleanField(default=False)
    has_sauna       = models.BooleanField(default=False)
    has_massage     = models.BooleanField(default=False)
    has_supermarket = models.BooleanField(default=False)

    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Branches'
        ordering = ['county', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_county_display()})"

    def amenity_tags(self):
        tags = [f"🛏️ {self.total_beds} Beds"]
        if self.has_pool:        tags.append("🏊 Pool")
        if self.has_gym:         tags.append("💪 Gym")
        if self.has_cinema:      tags.append("🎬 Cinema")
        if self.has_cafe:        tags.append("☕ Café")
        if self.has_game_zone:   tags.append("🎮 Game Zone")
        if self.has_parking:     tags.append("🅿️ Parking")
        if self.has_garden:      tags.append("🌿 Garden")
        if self.has_sauna:       tags.append("♨️ Sauna")
        if self.has_massage:     tags.append("💆 Massage")
        if self.has_supermarket: tags.append("🛒 Supermarket")
        return tags


# ──────────────────────────────────────────────
# ROOMS
# ──────────────────────────────────────────────

ROOM_TYPE_CHOICES = [
    ('deluxe',      'Deluxe Room'),
    ('ensuite',     'En-Suite Private'),
    ('private',     'Standard Private'),
    ('family',      'Family Room'),
    ('female_dorm', 'Female-Only Dorm'),
    ('mixed_dorm',  'Mixed Dorm Bed'),
]

ROOM_BADGE_CHOICES = [
    ('best',    'Best Room'),
    ('new',     'New'),
    ('popular', 'Most Popular'),
    ('ladies',  'Ladies Only'),
    ('',        'None'),
]


class Room(models.Model):
    """A room type offered at a specific branch."""
    branch          = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='rooms')
    room_type       = models.CharField(max_length=20, choices=ROOM_TYPE_CHOICES)
    name            = models.CharField(max_length=120)
    description     = models.TextField(blank=True)
    capacity        = models.PositiveSmallIntegerField(default=1)
    price_per_night = models.DecimalField(max_digits=8, decimal_places=2)
    badge           = models.CharField(max_length=20, choices=ROOM_BADGE_CHOICES, blank=True)
    breakfast_included = models.BooleanField(default=False)
    is_available    = models.BooleanField(default=True)

    has_private_bathroom = models.BooleanField(default=False)
    has_ac               = models.BooleanField(default=False)
    has_locker           = models.BooleanField(default=True)
    has_wifi             = models.BooleanField(default=True)
    has_smart_tv         = models.BooleanField(default=False)
    has_bathtub          = models.BooleanField(default=False)
    has_nespresso        = models.BooleanField(default=False)
    has_mini_fridge      = models.BooleanField(default=False)
    has_reading_light    = models.BooleanField(default=False)
    has_power_outlet     = models.BooleanField(default=True)
    has_keycard          = models.BooleanField(default=False)

    class Meta:
        ordering = ['price_per_night']

    def __str__(self):
        return f"{self.name} – {self.branch.name} (KES {self.price_per_night}/night)"

    def weekly_price(self):
        return self.price_per_night * 7

    def amenity_tags(self):
        tags = []
        if self.has_private_bathroom: tags.append("🚿 En-Suite")
        if self.has_ac:               tags.append("❄️ Air Con")
        if self.has_locker:           tags.append("🔒 Locker")
        if self.has_wifi:             tags.append("📶 Wi-Fi")
        if self.has_smart_tv:         tags.append("📺 Smart TV")
        if self.has_bathtub:          tags.append("🛁 Bathtub")
        if self.has_nespresso:        tags.append("☕ Nespresso")
        if self.has_mini_fridge:      tags.append("🧊 Mini Fridge")
        if self.has_reading_light:    tags.append("💡 Reading Light")
        if self.has_power_outlet:     tags.append("🔌 Power Outlet")
        if self.has_keycard:          tags.append("🔐 Keycard")
        return tags


# ──────────────────────────────────────────────
# SPACES / FACILITIES
# ──────────────────────────────────────────────

SPACE_CATEGORY_CHOICES = [
    ('social',      'Social'),
    ('food',        'Food & Drink'),
    ('wellness',    'Wellness'),
    ('recreation',  'Recreation'),
    ('convenience', 'Convenience'),
]


class Space(models.Model):
    """A communal space / facility at a branch."""
    SPACE_CATEGORY_CHOICES = SPACE_CATEGORY_CHOICES  # expose on the class for templates

    branch      = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='spaces')
    category    = models.CharField(max_length=20, choices=SPACE_CATEGORY_CHOICES)
    name        = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    icon_emoji  = models.CharField(max_length=10, blank=True)
    badge       = models.CharField(max_length=40, blank=True)
    is_wide     = models.BooleanField(default=False)
    tags        = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} @ {self.branch.name}"

    def tag_list(self):
        return [t.strip() for t in self.tags.split(',') if t.strip()]


# ──────────────────────────────────────────────
# STUDENT (custom user)
# ──────────────────────────────────────────────

class StudentManager(BaseUserManager):
    def create_user(self, admission_number, email, password=None, **extra_fields):
        if not admission_number:
            raise ValueError("Admission number is required")
        email = self.normalize_email(email)
        user  = self.model(admission_number=admission_number, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, admission_number, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(admission_number, email, password, **extra_fields)


class Student(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model — students log in with their admission number.

    IMPORTANT: Make sure your settings.py contains:
        AUTH_USER_MODEL = 'hostel_details.Student'
    """
    admission_number = models.CharField(max_length=30, unique=True)
    email            = models.EmailField(unique=True)
    first_name       = models.CharField(max_length=60)
    last_name        = models.CharField(max_length=60)
    phone            = models.CharField(max_length=20, blank=True)
    branch           = models.ForeignKey(
        Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='students'
    )

    # Prevent reverse accessor clashes with the default auth.User
    groups = models.ManyToManyField(
        'auth.Group',
        blank=True,
        related_name='student_set',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        blank=True,
        related_name='student_set',
        verbose_name='user permissions',
    )

    is_active   = models.BooleanField(default=True)
    is_staff    = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = StudentManager()

    USERNAME_FIELD  = 'admission_number'
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name']

    class Meta:
        verbose_name        = 'Student'
        verbose_name_plural = 'Students'

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.admission_number})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def initials(self):
        return (
            f"{self.first_name[0]}{self.last_name[0]}".upper()
            if self.first_name and self.last_name else "?"
        )


# ──────────────────────────────────────────────
# BOOKING
# ──────────────────────────────────────────────

BOOKING_STATUS_CHOICES = [
    ('pending',     'Pending'),
    ('confirmed',   'Confirmed'),
    ('checked_in',  'Checked In'),
    ('checked_out', 'Checked Out'),
    ('cancelled',   'Cancelled'),
]


class Booking(models.Model):
    # ForeignKey now correctly references the Student custom user model
    student      = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='bookings')
    room         = models.ForeignKey(Room,    on_delete=models.CASCADE, related_name='bookings')
    check_in     = models.DateField()
    check_out    = models.DateField()
    guests       = models.PositiveSmallIntegerField(default=1)
    status       = models.CharField(max_length=20, choices=BOOKING_STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes        = models.TextField(blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Booking #{self.pk} – {self.student} → {self.room}"

    def nights(self):
        return (self.check_out - self.check_in).days

    def save(self, *args, **kwargs):
        if self.check_in and self.check_out:
            self.total_amount = self.room.price_per_night * self.nights()
        super().save(*args, **kwargs)


# ──────────────────────────────────────────────
# WALLET / PAYMENTS
# ──────────────────────────────────────────────

TRANSACTION_TYPE_CHOICES = [
    ('credit', 'Credit'),
    ('debit',  'Debit'),
]


class WalletBalance(models.Model):
    """Denormalised balance record per student for fast dashboard reads."""
    # OneToOneField correctly references Student
    student    = models.OneToOneField(Student, on_delete=models.CASCADE, related_name='wallet')
    balance    = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student} — KES {self.balance}"


class Transaction(models.Model):
    # ForeignKey correctly references Student
    student          = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPE_CHOICES)
    amount           = models.DecimalField(max_digits=10, decimal_places=2)
    description      = models.CharField(max_length=255)
    reference        = models.CharField(max_length=60, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        sign = '+' if self.transaction_type == 'credit' else '-'
        return f"{sign}KES {self.amount} – {self.description} ({self.student})"


# ──────────────────────────────────────────────
# ANNOUNCEMENTS
# ──────────────────────────────────────────────

class Announcement(models.Model):
    branch    = models.ForeignKey(
        Branch, on_delete=models.CASCADE, null=True, blank=True,
        related_name='announcements',
        help_text="Leave blank to show to all branches."
    )
    title     = models.CharField(max_length=200)
    body      = models.TextField()
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        scope = self.branch.name if self.branch else "All Branches"
        return f"[{scope}] {self.title}"


# ──────────────────────────────────────────────
# CONTACT ENQUIRY
# ──────────────────────────────────────────────

class ContactEnquiry(models.Model):
    name        = models.CharField(max_length=120)
    email       = models.EmailField()
    phone       = models.CharField(max_length=20, blank=True)
    subject     = models.CharField(max_length=200, blank=True)
    message     = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Contact Enquiries'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} – {self.subject or 'No Subject'} ({self.created_at.date()})"


MPESA_PAYMENT_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('success', 'Success'),
    ('failed', 'Failed'),
]

MPESA_REFERENCE_TYPE_CHOICES = [
    ('wallet_topup', 'Wallet Top Up'),
    ('booking_payment', 'Booking Payment'),
]


class MpesaPayment(models.Model):
    """Tracks M-Pesa STK push lifecycle for reconciliation and callbacks."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='mpesa_payments')
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, null=True, blank=True, related_name='mpesa_payments')

    phone_number = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference_type = models.CharField(
        max_length=20,
        choices=MPESA_REFERENCE_TYPE_CHOICES,
        default='wallet_topup',
    )

    merchant_request_id = models.CharField(max_length=120, blank=True)
    checkout_request_id = models.CharField(max_length=120, unique=True)
    mpesa_receipt_number = models.CharField(max_length=60, blank=True)

    status = models.CharField(max_length=12, choices=MPESA_PAYMENT_STATUS_CHOICES, default='pending')
    result_code = models.IntegerField(null=True, blank=True)
    result_desc = models.CharField(max_length=255, blank=True)

    raw_response = models.JSONField(default=dict, blank=True)
    raw_callback = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"M-Pesa {self.checkout_request_id} ({self.status}) - {self.student}"