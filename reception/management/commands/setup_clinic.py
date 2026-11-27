
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from reception.models import Service


# Default services used only when they do not already exist.
# Owner-managed services and prices must never be overwritten.
SERVICES = [
    ("Consultation fees", "CONSULT", 1000),
    ("Blood slide (BS)", "TEST", 1000),
    ("MRDT", "TEST", 1000),
    ("WIDAL test", "TEST", 2000),
    ("Urinalysis", "TEST", 3000),
    ("Urine", "TEST", 1000),
    ("Stool", "TEST", 1000),
    ("HB", "TEST", 3000),
    ("PITC", "TEST", 2000),
    ("Sickle cell", "TEST", 10000),
    ("Syphilis (VDRL)", "TEST", 2000),
    ("Blood sugar (RBG)", "TEST", 2000),
    ("Hepatitis B", "TEST", 5000),
    ("Blood group", "TEST", 2000),
    ("urine sediment", "TEST", 1000),
    ("Foolblood picture (fbp)", "TEST", 10000),
    ("ESR", "TEST", 2000),
    ("BLeeding time &clothing time", "TEST", 1000),
    ("Upt.", "TEST", 1000),
    ("H.pylori Test", "TEST", 5000),
    ("Uric acid", "TEST", 5000),
]


class Command(BaseCommand):
    help = (
        "Create missing default clinic services without "
        "overwriting owner-managed services."
    )

    def handle(self, *args, **options):
        Group.objects.get_or_create(name="Owner")
        Group.objects.get_or_create(name="Receptionist")

        created_count = 0
        existing_count = 0

        for name, kind, price in SERVICES:
            service = Service.objects.filter(
                name__iexact=name
            ).first()

            if service is not None:
                # Preserve all existing owner-managed values.
                existing_count += 1
                continue

            Service.objects.create(
                name=name,
                kind=kind,
                price=price,
                active=True,
            )
            created_count += 1

        active_count = Service.objects.filter(active=True).count()
        total_count = Service.objects.count()

        self.stdout.write(
            self.style.SUCCESS(
                "Service initialization complete. "
                f"Created: {created_count}; "
                f"existing preserved: {existing_count}; "
                f"active services: {active_count}; "
                f"total services: {total_count}."
            )
        )
