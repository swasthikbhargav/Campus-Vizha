"""
Management command to seed the database with the pre-built events
that match the static eventDB in event-details.html.

Run: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from core.models import Event


SEED_EVENTS = [
    {
        'slug': 'tech-fest',
        'name': 'Tech Fest 2026',
        'category': 'Technical',
        'type': 'Paid',
        'price': 200,
        'date': '25 Feb 2026',
        'venue': 'IT Block Auditorium',
        'description': 'Annual flagship technical symposium featuring hackathons, paper presentations, and robotics. Join us for hands-on workshops on Unity Game Development.',
        'status': 'Approved',
        'organizer_name': 'CS Dept Team',
    },
    {
        'slug': 'coding-contest',
        'name': 'Coding Contest',
        'category': 'Technical',
        'type': 'Free',
        'price': 0,
        'date': '12 Mar 2026',
        'venue': 'Computer Lab 4',
        'description': 'A 12-hour algorithmic battle simulating competitive programming environs. Test your problem-solving skills against the best minds in the campus.',
        'status': 'Approved',
        'organizer_name': 'Programming Club',
    },
    {
        'slug': 'ai-expo',
        'name': 'AI Expo',
        'category': 'Technical',
        'type': 'Paid',
        'price': 150,
        'date': '20 Apr 2026',
        'venue': 'Main Library Hall',
        'description': 'Demonstrations and poster presentations surrounding modern AI agent architectures. Discover how artificial intelligence is shaping the future.',
        'status': 'Approved',
        'organizer_name': 'AI Research Club',
    },
    {
        'slug': 'cultural-night',
        'name': 'Cultural Night',
        'category': 'Cultural',
        'type': 'Paid',
        'price': 100,
        'date': '10 Mar 2026',
        'venue': 'Main Auditorium',
        'description': 'An evening of music, dance, and theatrical performances showcasing diverse student talents. Celebrate the rich cultural heritage of our campus.',
        'status': 'Approved',
        'organizer_name': 'Cultural Committee',
    },
    {
        'slug': 'cricket',
        'name': 'Inter-Department Cricket',
        'category': 'Sports',
        'type': 'Free',
        'price': 0,
        'date': '05 Apr 2026',
        'venue': 'College Ground',
        'description': 'Annual sports rivalry pitting all major engineering departments against each other. Come and support your department team!',
        'status': 'Approved',
        'organizer_name': 'Sports Committee',
    },
    {
        'slug': 'debate',
        'name': 'Debate Championship',
        'category': 'Literature',
        'type': 'Free',
        'price': 0,
        'date': '18 Apr 2026',
        'venue': 'Seminar Hall A',
        'description': 'A structured debate tournament covering contemporary sociological and technological issues. Voice your opinions and win exciting prizes.',
        'status': 'Approved',
        'organizer_name': 'Debate Society',
    },
    {
        'slug': 'ui-ux',
        'name': 'UI/UX Masterclass',
        'category': 'Workshop',
        'type': 'Paid',
        'price': 300,
        'date': '15 Mar 2026',
        'venue': 'Design Lab',
        'description': 'Hands-on Figma training focusing on user research, wireframing, and modern glassmorphism UI creation. Elevate your design skills.',
        'status': 'Approved',
        'organizer_name': 'Design Club',
    },
    {
        'slug': 'cybersecurity',
        'name': 'Cybersecurity 101',
        'category': 'Workshop',
        'type': 'Paid',
        'price': 500,
        'date': '22 Mar 2026',
        'venue': 'Lab 2',
        'description': 'Learn the basics of ethical hacking, network analysis, and securing modern web applications. Protect your digital assets.',
        'status': 'Approved',
        'organizer_name': 'Cyber Security Club',
    },
]


class Command(BaseCommand):
    help = 'Seed the database with pre-built campus events'

    def handle(self, *args, **options):
        created_count = 0
        skipped_count = 0

        for event_data in SEED_EVENTS:
            slug = event_data.pop('slug')
            event, created = Event.objects.update_or_create(
                slug=slug,
                defaults={**event_data, 'is_seeded': True}
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'  Created: {event.name}'))
            else:
                skipped_count += 1
                self.stdout.write(f'  Updated: {event.name}')

        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {created_count} events created, {skipped_count} events updated.'
        ))
