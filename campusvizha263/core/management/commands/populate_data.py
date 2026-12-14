from django.core.management.base import BaseCommand
from core.models import CustomUser, Event, Registration
import random

class Command(BaseCommand):
    help = 'Populate 30 dummy students'

    def handle(self, *args, **kwargs):
        DEPTS = ['CSE', 'ECE', 'MECH', 'CIVIL', 'IT', 'BCA', 'MBA', 'CyberSecurity']
        NAMES = [
            'Arjun Rao', 'Sneha Kapoor', 'Vikram Singh', 'Ananya Iyer', 'Rahul Sharma',
            'Ishita Bose', 'Karthik Raja', 'Meera Nair', 'Aditya Verma', 'Rohini Gupta',
            'Siddharth Jain', 'Priyanka Das', 'Varun Reddy', 'Tanya Mishra', 'Akash Patel',
            'Divya Malhotra', 'Rohan Bhatia', 'Sanjana Roy', 'Amit Trivedi', 'Preeti Desai',
            'Nikhil Saxena', 'Krutika Shah', 'Harsh Vardhan', 'Pooja Hegde', 'Manish Pandey',
            'Shreya Ghoshal', 'Umesh Yadav', 'Kavya Madhavan', 'Suresh Raina', 'Deepika Padukone'
        ]

        # Get or create an organizer
        org, _ = CustomUser.objects.get_or_create(
            username='org_dummy',
            defaults={
                'name': 'Organizer Dummy',
                'email': 'org@test.com',
                'role': 'organizer',
                'is_approved': True
            }
        )
        if _:
            org.set_unusable_password()
            org.save()

        # Create Events if none exist
        if Event.objects.count() < 3:
            Event.objects.create(name='Global Hackathon', organizer=org, category='Technical', venue='Hall A', date='2026-05-15')
            Event.objects.create(name='Inter-College Dance', organizer=org, category='Cultural', venue='Auditorium', date='2026-05-20')
            Event.objects.create(name='Startup Pitch', organizer=org, category='Technical', venue='Conference Room', date='2026-06-01')

        events = list(Event.objects.all())

        for i, name in enumerate(NAMES):
            username = f"std_{i}_{name.split()[0].lower()}"
            student, s_created = CustomUser.objects.get_or_create(
                username=username,
                defaults={
                    'name': name,
                    'email': f"{username}@example.com",
                    'role': 'student',
                    'is_approved': True
                }
            )
            if s_created:
                student.set_unusable_password()
                student.save()
            
            # Pick 1-3 events
            for ev in random.sample(events, random.randint(1, min(3, len(events)))):
                Registration.objects.get_or_create(
                    student=student,
                    event=ev,
                    defaults={
                        'status': random.choice(['Completed', 'Pending']),
                        'dept': random.choice(DEPTS),
                        'reg_no': f"2026CV{1000 + i}"
                    }
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully added {len(NAMES)} dummy students'))
