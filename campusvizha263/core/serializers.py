from rest_framework import serializers
from .models import CustomUser, Event, Registration, Feedback, PerformanceMetrics


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'name', 'email', 'role']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = CustomUser
        fields = ['username', 'name', 'email', 'password', 'role']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user


class EventSerializer(serializers.ModelSerializer):
    organizer_display = serializers.SerializerMethodField()
    registration_count = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'name', 'category', 'type', 'price',
            'date', 'venue', 'description', 'reg_deadline', 'organizer_display',
            'organizer_name', 'status', 'slug', 'registration_count', 'created_at'
        ]
        read_only_fields = ['id', 'status', 'organizer_display', 'registration_count', 'created_at']

    def get_organizer_display(self, obj):
        if obj.organizer:
            return obj.organizer.name or obj.organizer.username
        return obj.organizer_name

    def get_registration_count(self, obj):
        return obj.registrations.count()


class RegistrationSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source='event.name', read_only=True)
    event_date = serializers.CharField(source='event.date', read_only=True)
    event_venue = serializers.CharField(source='event.venue', read_only=True)
    student_name = serializers.CharField(source='student.name', read_only=True)

    class Meta:
        model = Registration
        fields = [
            'id', 'event', 'event_name', 'event_date', 'event_venue',
            'student_name', 'dept', 'reg_no', 'status', 'attendance_marked', 'registered_at'
        ]
        read_only_fields = ['id', 'event_name', 'event_date', 'event_venue', 'student_name', 'attendance_marked', 'registered_at']

class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = ['id', 'name', 'email', 'event_name', 'message', 'rating', 'submitted_at', 'student']
        read_only_fields = ['id', 'submitted_at', 'student']

class PerformanceMetricsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerformanceMetrics
        fields = '__all__'
