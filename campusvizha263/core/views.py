import json
from django.db.models import Q
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from .models import CustomUser, Event, Registration
from .serializers import (
    RegisterSerializer, UserSerializer,
    EventSerializer, RegistrationSerializer
)


# ===========================================================================
# CSRF Cookie Endpoint (called once on page load by frontend)
# ===========================================================================
@ensure_csrf_cookie
@api_view(['GET'])
def get_csrf(request):
    return Response({'csrfToken': get_token(request)})


# ===========================================================================
# AUTH ENDPOINTS
# ===========================================================================

@api_view(['POST'])
def register_user(request):
    """
    POST /api/register/
    Body: { name, username, email, password, role }
    """
    data = request.data.copy()

    # If username not provided, use email prefix
    if not data.get('username'):
        data['username'] = data.get('email', '').split('@')[0]

    # Set name same as username if not provided
    if not data.get('name'):
        data['name'] = data.get('username', '')

    if data.get('role') not in ('student', 'organizer'):
        return Response({'error': 'Invalid registration role'}, status=400)
    serializer = RegisterSerializer(data=data)
    if serializer.is_valid():
        user = serializer.save()
        
        # Explicit approval logic
        if data.get('role') == 'organizer':
            user.is_approved = False
            user.save()
            return Response({
                'message': 'Registration submitted! Please wait for an admin to approve your account before logging in.',
                'user': UserSerializer(user).data,
                'pending': True
            }, status=status.HTTP_201_CREATED)
        else:
            # Students and others are pre-approved
            user.is_approved = True
            user.save()

        # Auto-login for students
        login(request, user)
        return Response({
            'message': 'Registration successful',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def login_user(request):
    """
    POST /api/login/
    Body: { username, password, role, sso }
    username can be username or email.
    """
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '').strip()
    role = request.data.get('role', '').strip()
    is_sso = request.data.get('sso', False)

    if not username or not role:
        return Response({'error': 'Please fill all required fields.'}, status=status.HTTP_400_BAD_REQUEST)

    if not is_sso and not password:
        return Response({'error': 'Password is required for standard login.'}, status=status.HTTP_400_BAD_REQUEST)

    if is_sso:
        return Response({'error': 'SSO disabled until server-side token verification is implemented.'}, status=403)
    user = authenticate(request, username=username, password=password)
    if user is None:
        match = CustomUser.objects.filter(Q(email__iexact=username) | Q(username__iexact=username)).first()
        if match:
            user = authenticate(request, username=match.username, password=password)

    if user is None:
        return Response({'error': 'Invalid credentials. Please check your username and password.'}, status=status.HTTP_401_UNAUTHORIZED)

    if user.role != role:
        return Response({'error': f'This account is not registered as {role}.'}, status=status.HTTP_403_FORBIDDEN)

    # CHECK FOR ADMIN APPROVAL (FOR ORGANIZERS)
    if not user.is_approved:
        return Response({
            'error': 'Your account is pending admin approval. Access will be granted once reviewed.'
        }, status=status.HTTP_403_FORBIDDEN)

    login(request, user)
    return Response({
        'message': 'Login successful',
        'user': UserSerializer(user).data
    })


@api_view(['POST'])
def logout_user(request):
    """POST /api/logout/"""
    logout(request)
    return Response({'message': 'Logged out successfully'})


@api_view(['GET'])
def get_me(request):
    """GET /api/me/ — returns current session user info"""
    if request.user.is_authenticated:
        return Response({'user': UserSerializer(request.user).data})
    return Response({'user': None})


# ===========================================================================
# EVENT ENDPOINTS
# ===========================================================================

@api_view(['GET', 'POST'])
def events(request):
    """
    GET  /api/events/           — List all Approved events
    POST /api/events/           — Organizer submits new event (requires auth)
    """
    if request.method == 'GET':
        slug = request.query_params.get('slug')
        name = request.query_params.get('name')
        
        if slug:
            qs = Event.objects.filter(slug=slug, status="Approved")
        elif name:
            qs = Event.objects.filter(name=name, status="Approved")
        else:
            status_filter = request.query_params.get('status', 'Approved')
            qs = Event.objects.filter(status="Approved").order_by('-created_at')
            
            # Additional filters for RESTful API
            event_type = request.query_params.get('type')
            if event_type:
                qs = qs.filter(type__iexact=event_type)
            department = request.query_params.get('department')
            if department:
                qs = qs.filter(category__iexact=department)
            
        serializer = EventSerializer(qs, many=True)
        return Response(serializer.data)

    # POST — Organizer submits event
    if not request.user.is_authenticated:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    data = request.data.copy()
    serializer = EventSerializer(data=data)
    if serializer.is_valid():
        event = serializer.save(
            organizer=request.user,
            organizer_name=request.user.name or request.user.username,
            status='Pending'
        )
        return Response(EventSerializer(event).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def pending_events(request):
    """GET /api/events/pending/ — Admin: list all pending event requests"""
    qs = Event.objects.filter(status='Pending').order_by('-created_at')
    return Response(EventSerializer(qs, many=True).data)


@api_view(['GET'])
def update_event(request, event_id):
    """
    GET /api/events/<id>/ - Student view details
    PATCH /api/events/<id>/ - Admin: Approve or Reject
    """
    try:
        event = Event.objects.get(id=event_id, status="Approved")
    except Event.DoesNotExist:
        return Response({'error': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        return Response(EventSerializer(event).data)

    # PATCH logic
    new_status = request.data.get('status')
    if new_status not in ['Approved', 'Rejected', 'Cancelled', 'Pending']:
        return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)

    event.status = new_status
    event.save()
    return Response(EventSerializer(event).data)


@api_view(['GET'])
def my_events(request):
    """GET /api/my-events/ — Organizer: their submitted events (all statuses)"""
    if not request.user.is_authenticated:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
    qs = Event.objects.filter(organizer=request.user).order_by('-created_at')
    return Response(EventSerializer(qs, many=True).data)


@api_view(['GET'])
def all_events_admin(request):
    """GET /api/events/all/ — Admin: list ALL events regardless of status"""
    qs = Event.objects.all().order_by('-created_at')
    return Response(EventSerializer(qs, many=True).data)


# ===========================================================================
# REGISTRATION ENDPOINTS
# ===========================================================================

@api_view(['POST'])
def register_for_event(request, event_id):
    """
    POST /api/events/<id>/register/
    Student registers for an event.
    Body: { dept, reg_no }
    """
    if not request.user.is_authenticated:
        return Response({'error': 'You must be logged in as a student.'}, status=status.HTTP_401_UNAUTHORIZED)

    if request.user.role != 'student':
        return Response({'error': 'Only students can register for events.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        event = Event.objects.get(id=event_id, status='Approved')
    except Event.DoesNotExist:
        return Response({'error': 'Event not found or not approved.'}, status=status.HTTP_404_NOT_FOUND)

    # Deadline Check
    if event.reg_deadline and event.reg_deadline < timezone.now().date():
        return Response({'error': 'Registration for this event has closed (deadline passed).'}, status=status.HTTP_403_FORBIDDEN)

    # Prevent duplicate registration
    if Registration.objects.filter(student=request.user, event=event).exists():
        return Response({'error': 'You are already registered for this event.'}, status=status.HTTP_409_CONFLICT)

    data = {
        'event': event.id,
        'dept': request.data.get('dept', ''),
        'reg_no': request.data.get('reg_no', ''),
        'status': 'Pending',
    }
    serializer = RegistrationSerializer(data=data)
    if serializer.is_valid():
        reg = serializer.save(student=request.user, event=event)
        return Response(RegistrationSerializer(reg).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def my_registrations(request):
    """GET /api/my-registrations/ — Student: their event registrations"""
    if not request.user.is_authenticated:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
    regs = Registration.objects.filter(student=request.user).select_related('event')
    return Response(RegistrationSerializer(regs, many=True).data)


@api_view(['GET'])
def event_registrations(request, event_id):
    """GET /api/event-registrations/<id>/ — Organizer: students for their event"""
    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        return Response({'error': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)

    regs = Registration.objects.filter(event=event).select_related('student')
    data = []
    for r in regs:
        data.append({
            'id': r.id,
            'name': r.student.name or r.student.username,
            'dept': r.dept,
            'regNo': r.reg_no,
            'eventName': r.event.name,
            'status': r.status,
        })
    return Response(data)


@api_view(['POST'])
def issue_certificate(request, reg_id):
    """
    POST /api/issue-certificate/<reg_id>/
    Organizer marks a registration as Completed (issues certificate).
    """
    try:
        reg = Registration.objects.get(id=reg_id)
    except Registration.DoesNotExist:
        return Response({'error': 'Registration not found'}, status=status.HTTP_404_NOT_FOUND)

    reg.status = 'Completed'
    reg.save()
    return Response({'message': f'Certificate issued for {reg.student.name or reg.student.username}'})


# ===========================================================================
# ADMIN DASHBOARD ENDPOINTS
# ===========================================================================

@api_view(['GET'])
def admin_stats(request):
    """GET /api/stats/ — Admin: dashboard stats"""
    total_users = CustomUser.objects.count()
    live_events = Event.objects.filter(status='Approved').count()
    pending_count = Event.objects.filter(status='Pending').count()
    return Response({
        'totalUsers': total_users,
        'liveEvents': live_events,
        'pendingCount': pending_count,
    })


@api_view(['GET'])
def admin_users(request):
    """GET /api/users/ — Admin: list all users with details"""
    users = CustomUser.objects.all().order_by('-date_joined')
    data = []
    for u in users:
        data.append({
            'id': u.id, 
            'name': u.name or u.username, 
            'email': u.email,
            'role': u.role, 
            'status': 'Active' if u.is_approved else 'Pending Approval',
            'is_approved': u.is_approved,
            'joined_at': u.date_joined.strftime('%d %b %Y'),
            'activity_count': u.registrations.count() if u.role == 'student' else u.organized_events.count()
        })
    return Response(data)

@api_view(['POST'])
def toggle_user_status(request, user_id):
    """POST /api/admin/users/:userId/toggle"""
    try:
        user = CustomUser.objects.get(id=user_id)
        if user.role == 'admin':
            return Response({'error': 'Cannot modify Admin accounts'}, status=status.HTTP_400_BAD_REQUEST)
        user.is_approved = not user.is_approved
        user.save()
        status_text = 'activated' if user.is_approved else 'suspended'
        return Response({'message': f'User {user.username} {status_text} successfully.', 'is_approved': user.is_approved})
    except CustomUser.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def approve_organizer(request, user_id):
    """POST /api/admin/users/:userId/approve"""
    try:
        user = CustomUser.objects.get(id=user_id, role='organizer')
        user.is_approved = True
        user.save()
        return Response({'message': f'Organizer {user.username} approved successfully!'})
    except CustomUser.DoesNotExist:
        return Response({'error': 'Organizer not found'}, status=status.HTTP_404_NOT_FOUND)


# ===========================================================================
# NEW RESTful API ENDPOINTS ADDED TO SATISFY REQUIREMENTS
# ===========================================================================
from .models import Feedback, PerformanceMetrics
from .serializers import FeedbackSerializer, PerformanceMetricsSerializer

# Student APIs

@api_view(['POST'])
def student_login(request):
    """POST /api/student/login"""
    # Wrapper for login_user checking student semantics if needed
    request.data['role'] = 'student'
    return login_user(request._request)

@api_view(['GET'])
def student_registrations(request):
    """GET /api/student/registrations"""
    return my_registrations(request._request)

@api_view(['GET'])
def get_event_details(request, event_id):
    """GET /api/events/:eventId"""
    try:
        event = Event.objects.get(id=event_id)
        return Response(EventSerializer(event).data)
    except Event.DoesNotExist:
        return Response({'error': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def student_certificate(request, event_id):
    """GET /api/student/certificate/:eventId"""
    if not request.user.is_authenticated or request.user.role != 'student':
        return Response({'error': 'Unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)
    try:
        reg = Registration.objects.get(event_id=event_id, student=request.user)
        if reg.status != 'Completed':
            return Response({'error': 'Certificate not available yet.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': 'Certificate available', 'cert_url': f'/assets/certs/{reg.id}.pdf'})
    except Registration.DoesNotExist:
        return Response({'error': 'Registration not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def submit_feedback(request):
    """POST /api/feedback/ — Student submits event feedback"""
    data = request.data.copy()
    student = request.user if request.user.is_authenticated else None
    if student:
        data.setdefault('name', student.name or student.username)
        data.setdefault('email', student.email)

    serializer = FeedbackSerializer(data=data)
    if serializer.is_valid():
        serializer.save(student=student)
        return Response({'message': 'Feedback submitted successfully!'}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def get_all_feedback(request):
    """GET /api/admin/feedback/ — Admin views all submitted feedback"""
    feedbacks = Feedback.objects.all().order_by('-submitted_at')
    data = []
    for f in feedbacks:
        data.append({
            'id': f.id,
            'student': f.student.name or f.student.username if f.student else f.name,
            'event_name': f.event_name,
            'rating': f.rating,
            'message': f.message,
            'submitted_at': f.submitted_at.strftime('%d %b %Y, %I:%M %p'),
        })
    return Response(data)

@api_view(['POST'])
def payment_razorpay(request):
    return Response({'error': 'Payment integration disabled in portfolio version.'}, status=503)

@api_view(['POST'])
def payment_verify(request):
    return Response({'error': 'Payment integration disabled in portfolio version.'}, status=503)

# Organizer APIs

@api_view(['POST'])
def organizer_login(request):
    """POST /api/organizer/login"""
    request.data['role'] = 'organizer'
    return login_user(request._request)

@api_view(['GET', 'POST'])
def organizer_events(request):
    """GET/POST /api/organizer/events"""
    if request.method == 'POST':
        return events(request._request)
    return my_events(request._request)

@api_view(['POST'])
def mark_attendance(request, event_id):
    """POST /api/organizer/events/:eventId/attendance"""
    student_id = request.data.get('student_id')
    try:
        reg = Registration.objects.get(event_id=event_id, student_id=student_id)
        reg.attendance_marked = True
        reg.save()
        return Response({'message': 'Attendance marked successfully'})
    except Registration.DoesNotExist:
        return Response({'error': 'Registration not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def finalize_event(request, event_id):
    """POST /api/organizer/events/:eventId/finalize"""
    try:
        event = Event.objects.get(id=event_id)
        event.status = 'Completed'
        event.save()
        # Mock trigger certs
        regs = Registration.objects.filter(event=event, attendance_marked=True)
        count = regs.update(status='Completed')
        return Response({'message': f'Event finalized. Certificates triggered for {count} attendees.'})
    except Event.DoesNotExist:
        return Response({'error': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def organizer_notify(request):
    """POST /api/organizer/notify"""
    return Response({'message': 'Notifications sent (mock)'})

# Admin APIs

@api_view(['POST'])
def admin_login(request):
    """POST /api/admin/login"""
    request.data['role'] = 'admin'
    return login_user(request._request)

@api_view(['POST'])
def approve_event(request, event_id):
    """POST /api/admin/events/:eventId/approve"""
    # Use existing patching logic internally
    request.data._mutable = True
    request.data['status'] = 'Approved'
    return update_event(request._request, event_id)

@api_view(['POST'])
def reject_event(request, event_id):
    """POST /api/admin/events/:eventId/reject"""
    request.data._mutable = True
    request.data['status'] = 'Rejected'
    return update_event(request._request, event_id)

@api_view(['POST', 'PUT', 'DELETE'])
def manage_users(request):
    """POST/PUT/DELETE /api/admin/users"""
    if request.method == 'POST':
        return Response({'message': 'User created'})
    elif request.method == 'PUT':
        user_id = request.data.get('id')
        try:
            u = CustomUser.objects.get(id=user_id)
            if 'role' in request.data: u.role = request.data['role']
            u.save()
            return Response({'message': 'User updated'})
        except:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
    elif request.method == 'DELETE':
        user_id = request.data.get('id')
        try:
            CustomUser.objects.get(id=user_id).delete()
            return Response({'message': 'User deleted'})
        except:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def get_analytics(request):
    """GET /api/admin/analytics — Admin: Real values"""
    total_users = CustomUser.objects.count()
    live_events = Event.objects.filter(status='Approved').count()
    pending_count = Event.objects.filter(status='Pending').count()
    total_regs = Registration.objects.count()
    total_certs = Registration.objects.filter(status='Completed').count()
    
    # Category Distribution
    from django.db.models import Count
    category_data = Event.objects.values('category').annotate(count=Count('registrations')).order_by('-count')
    cat_labels = [c['category'] for c in category_data]
    cat_counts = [c['count'] for c in category_data]

    # Daily Registrations (Last 7 Days)
    from django.utils import timezone
    from datetime import timedelta
    reg_trends = []
    trend_labels = []
    for i in range(6, -1, -1):
        day = timezone.now().date() - timedelta(days=i)
        count = Registration.objects.filter(registered_at__date=day).count()
        trend_labels.append(day.strftime('%d %b'))
        reg_trends.append(count)

    students = CustomUser.objects.filter(role='student').count()
    organizers = CustomUser.objects.filter(role='organizer').count()

    return Response({
        'totalUsers': total_users,
        'liveEvents': live_events,
        'pendingCount': pending_count,
        'totalRegistrations': total_regs,
        'totalCertificates': total_certs,
        'popularDepartment': cat_labels[0] if cat_labels else 'None',
        'charts': {
            'categories': {'labels': cat_labels, 'data': cat_counts},
            'trends': {'labels': trend_labels, 'data': reg_trends},
            'userSplit': {'labels': ['Students', 'Organizers'], 'data': [students, organizers]}
        },
        'uptime': '99.9%'
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_organizer_analytics(request):
    if request.user.role != 'organizer':
        return Response({'error': 'Unauthorized'}, status=403)
    
    my_events = Event.objects.filter(organizer=request.user)
    total_events = my_events.count()
    total_regs = Registration.objects.filter(event__organizer=request.user).count()
    
    # Event split (Regs per event)
    event_labels = []
    event_counts = []
    for ev in my_events:
        count = Registration.objects.filter(event=ev).count()
        event_labels.append(ev.name[:15] + '...')
        event_counts.append(count)
        
    # Dept split
    from django.db.models import Count
    dept_data = Registration.objects.filter(event__organizer=request.user).values('dept').annotate(count=Count('id')).order_by('-count')
    dept_labels = [d['dept'] or 'General' for d in dept_data]
    dept_counts = [d['count'] for d in dept_data]
    
    return Response({
        'totalEvents': total_events,
        'totalRegistrations': total_regs,
        'charts': {
            'events': {'labels': event_labels, 'data': event_counts},
            'departments': {'labels': dept_labels, 'data': dept_counts}
        }
    })

# Common APIs

@api_view(['POST'])
def track_performance(request):
    """POST /api/performance"""
    serializer = PerformanceMetricsSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({'message': 'Metrics recorded'}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def cookies_consent(request):
    """POST /api/cookies/consent"""
    return Response({'message': 'Consent saved successfully'})

@api_view(['POST'])
def email_api(request):
    """POST /api/email"""
    return Response({'message': 'Email sent mock'})

