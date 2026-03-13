from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import (
    Branch, Room, Space, Student, Booking,
    WalletBalance, Transaction, Announcement, ContactEnquiry, MpesaPayment,
)


# ──────────────────────────────────────────────
# BRANCH
# ──────────────────────────────────────────────

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display  = ('name', 'county_display', 'total_beds', 'badge', 'amenity_summary', 'is_active')
    list_filter   = ('county', 'badge', 'is_active')
    search_fields = ('name', 'address', 'phone')
    list_editable = ('is_active',)
    ordering      = ('county', 'name')

    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'county', 'address', 'phone', 'badge', 'total_beds', 'is_active')
        }),
        ('Amenities', {
            'fields': (
                ('has_pool', 'has_gym', 'has_cinema'),
                ('has_cafe', 'has_game_zone', 'has_parking'),
                ('has_garden', 'has_sauna', 'has_massage', 'has_supermarket'),
            )
        }),
    )

    @admin.display(description='County')
    def county_display(self, obj):
        return obj.get_county_display()

    @admin.display(description='Amenities')
    def amenity_summary(self, obj):
        icons = []
        if obj.has_pool:        icons.append('🏊')
        if obj.has_gym:         icons.append('💪')
        if obj.has_cinema:      icons.append('🎬')
        if obj.has_cafe:        icons.append('☕')
        if obj.has_game_zone:   icons.append('🎮')
        if obj.has_parking:     icons.append('🅿️')
        if obj.has_garden:      icons.append('🌿')
        if obj.has_sauna:       icons.append('♨️')
        if obj.has_massage:     icons.append('💆')
        if obj.has_supermarket: icons.append('🛒')
        return ' '.join(icons) or '—'


# ──────────────────────────────────────────────
# ROOM
# ──────────────────────────────────────────────

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display  = ('name', 'room_type', 'branch', 'price_per_night', 'badge',
                     'breakfast_included', 'is_available')
    list_filter   = ('room_type', 'branch__county', 'badge', 'is_available', 'breakfast_included')
    search_fields = ('name', 'branch__name', 'description')
    list_editable = ('price_per_night', 'is_available')
    ordering      = ('price_per_night',)

    fieldsets = (
        ('Room Info', {
            'fields': ('branch', 'room_type', 'name', 'description', 'capacity',
                       'price_per_night', 'badge', 'breakfast_included', 'is_available')
        }),
        ('Amenities', {
            'fields': (
                ('has_private_bathroom', 'has_ac', 'has_wifi'),
                ('has_smart_tv', 'has_bathtub', 'has_nespresso'),
                ('has_locker', 'has_mini_fridge', 'has_keycard'),
                ('has_reading_light', 'has_power_outlet'),
            )
        }),
    )


# ──────────────────────────────────────────────
# SPACE
# ──────────────────────────────────────────────

@admin.register(Space)
class SpaceAdmin(admin.ModelAdmin):
    list_display  = ('name', 'category', 'branch', 'icon_emoji', 'badge', 'is_wide')
    list_filter   = ('category', 'branch__county', 'is_wide')
    search_fields = ('name', 'description', 'branch__name')
    ordering      = ('category', 'name')


# ──────────────────────────────────────────────
# STUDENT (custom user)
# ──────────────────────────────────────────────

@admin.register(Student)
class StudentAdmin(UserAdmin):
    model = Student

    list_display   = ('admission_number', 'get_full_name', 'email', 'branch',
                      'is_active', 'is_staff', 'date_joined')
    list_filter    = ('is_active', 'is_staff', 'branch__county')
    search_fields  = ('admission_number', 'first_name', 'last_name', 'email')
    ordering       = ('-date_joined',)
    list_editable  = ('is_active',)

    fieldsets = (
        ('Credentials', {'fields': ('admission_number', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'email', 'phone', 'branch')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser',
                                    'groups', 'user_permissions')}),
        ('Dates', {'fields': ('date_joined', 'last_login')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('admission_number', 'email', 'first_name', 'last_name',
                       'password1', 'password2', 'branch'),
        }),
    )
    readonly_fields = ('date_joined', 'last_login')

    # Override because USERNAME_FIELD is not 'username'
    filter_horizontal = ('groups', 'user_permissions')


# ──────────────────────────────────────────────
# BOOKING
# ──────────────────────────────────────────────

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display  = ('id', 'student', 'room', 'check_in', 'check_out',
                     'nights_display', 'total_amount', 'status', 'created_at')
    list_filter   = ('status', 'room__branch', 'check_in')
    search_fields = ('student__admission_number', 'student__first_name',
                     'student__last_name', 'room__name')
    list_editable = ('status',)
    date_hierarchy = 'check_in'
    ordering      = ('-created_at',)
    readonly_fields = ('total_amount', 'created_at', 'updated_at')

    @admin.display(description='Nights')
    def nights_display(self, obj):
        return obj.nights()

    def status_badge(self, obj):
        colours = {
            'pending':     '#f0ad4e',
            'confirmed':   '#5cb85c',
            'checked_in':  '#5bc0de',
            'checked_out': '#9A7060',
            'cancelled':   '#d9534f',
        }
        colour = colours.get(obj.status, '#ccc')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;'
            'border-radius:12px;font-size:11px;">{}</span>',
            colour, obj.get_status_display()
        )
    status_badge.short_description = 'Status'


# ──────────────────────────────────────────────
# WALLET & TRANSACTIONS
# ──────────────────────────────────────────────

@admin.register(WalletBalance)
class WalletBalanceAdmin(admin.ModelAdmin):
    list_display  = ('student', 'balance', 'updated_at')
    search_fields = ('student__admission_number', 'student__first_name', 'student__last_name')
    readonly_fields = ('updated_at',)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ('student', 'transaction_type', 'amount_display', 'description',
                     'reference', 'created_at')
    list_filter   = ('transaction_type', 'created_at')
    search_fields = ('student__admission_number', 'description', 'reference')
    date_hierarchy = 'created_at'
    ordering      = ('-created_at',)
    readonly_fields = ('created_at',)

    @admin.display(description='Amount')
    def amount_display(self, obj):
        sign   = '+' if obj.transaction_type == 'credit' else '-'
        colour = '#4CAF7D' if obj.transaction_type == 'credit' else '#C1643C'
        return format_html(
            '<span style="color:{};font-weight:600;">{} KES {}</span>',
            colour, sign, obj.amount
        )


# ──────────────────────────────────────────────
# ANNOUNCEMENTS
# ──────────────────────────────────────────────

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display  = ('title', 'branch', 'is_pinned', 'created_at')
    list_filter   = ('is_pinned', 'branch')
    search_fields = ('title', 'body')
    list_editable = ('is_pinned',)
    ordering      = ('-is_pinned', '-created_at')


# ──────────────────────────────────────────────
# CONTACT ENQUIRY
# ──────────────────────────────────────────────

@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display  = ('name', 'email', 'phone', 'subject_short', 'is_resolved', 'created_at')
    list_filter   = ('is_resolved', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    list_editable = ('is_resolved',)
    date_hierarchy = 'created_at'
    ordering      = ('-created_at',)
    readonly_fields = ('created_at',)

    @admin.display(description='Subject')
    def subject_short(self, obj):
        return (obj.subject[:50] + '…') if len(obj.subject) > 50 else obj.subject or '—'


@admin.register(MpesaPayment)
class MpesaPaymentAdmin(admin.ModelAdmin):
    list_display = (
        'checkout_request_id', 'student', 'amount', 'phone_number',
        'status', 'result_code', 'mpesa_receipt_number', 'created_at'
    )
    list_filter = ('status', 'reference_type', 'created_at')
    search_fields = ('checkout_request_id', 'merchant_request_id', 'mpesa_receipt_number', 'student__admission_number')
    readonly_fields = ('raw_response', 'raw_callback', 'created_at', 'updated_at')
