from django.contrib.auth.models import AbstractUser
from django.db import models


ROLE_CHOICES = [
    ('student', 'Student'),
    ('organizer', 'Organizer'),
    ('admin', 'Admin'),
]

EVENT_STATUS_CHOICES = [
    ('Pending', 'Pending'),
    ('Approved', 'Approved'),
    ('Rejected', 'Rejected'),
    ('Cancelled', 'Cancelled'),
]

REGISTRATION_STATUS_CHOICES = [
    ('Pending', 'Pending'),
    ('Confirmed', 'Confirmed'),
    ('Completed', 'Completed'),
    ('Waitlisted', 'Waitlisted'),
]


class CustomUser(AbstractUser):
    """Extended user model with role and full name."""
    name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    is_approved = models.BooleanField(default=True)  # New field for organizer moderation

    # Use email as the login identifier
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'role']

    def __str__(self):
        return f"{self.username} ({self.role})"


class Event(models.Model):
    """Represents a campus event submitted by an organizer."""
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100)   # Technical / Non-Technical / Workshop
    type = models.CharField(max_length=10, default='Free')  # Free / Paid
    price = models.IntegerField(default=0)
    date = models.CharField(max_length=50)          # Stored as string to match frontend
    venue = models.CharField(max_length=200)
    description = models.TextField()
    organizer = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='organized_events'
    )
    organizer_name = models.CharField(max_length=150, blank=True)  # Denormalized for display
    status = models.CharField(max_length=20, choices=EVENT_STATUS_CHOICES, default='Pending')
    reg_deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Built-in events (pre-seeded, not submitted via organizer)
    is_seeded = models.BooleanField(default=False)

    # For the event-details.html eventDB mapping
    slug = models.SlugField(max_length=100, unique=True, blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Event.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.status})"


class Registration(models.Model):
    """A student's registration for an event."""
    student = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='registrations'
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'
    )
    dept = models.CharField(max_length=100)
    reg_no = models.CharField(max_length=50, blank=True)
    status = models.CharField(
        max_length=20,
        choices=REGISTRATION_STATUS_CHOICES,
        default='Pending'
    )
    attendance_marked = models.BooleanField(default=False)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'event')  # Prevent duplicate registrations

    def __str__(self):
        return f"{self.student.username} -> {self.event.name} ({self.status})"

class Feedback(models.Model):
    student = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='feedbacks'
    )
    name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    event_name = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    rating = models.IntegerField(default=5)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback by {self.name} for {self.event_name} ({self.rating}⭐)"

class PerformanceMetrics(models.Model):
    load_time = models.FloatField(default=0.0)
    navigation_time = models.FloatField(default=0.0)
    user_agent = models.TextField(blank=True, null=True)
    path = models.CharField(max_length=255, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)
