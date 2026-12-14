
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.apps import apps


class Command(BaseCommand):
    help = "Safely import Current Affairs without overwriting existing records"

    def handle(self, *args, **options):
        project_root = Path.cwd()
        fixture_path = project_root / "current_affairs_export.json"

        if not fixture_path.exists():
            raise CommandError(f"Export file not found: {fixture_path}")

        with fixture_path.open(encoding="utf-8") as file:
            records = json.load(file)

        CurrentAffair = apps.get_model("jobportal", "CurrentAffair")
        Job = apps.get_model("jobportal", "Job")

        created = 0
        skipped = 0

        with transaction.atomic():
            for record in records:
                if record.get("model") != "jobportal.currentaffair":
                    continue

                pk = record.get("pk")
                fields = record.get("fields", {}).copy()

                # Skip records that already exist
                if CurrentAffair.objects.filter(pk=pk).exists():
                    skipped += 1
                    continue

                # Safely restore the optional Job relationship
                job_id = fields.pop("job", None)

                if job_id and Job.objects.filter(pk=job_id).exists():
                    fields["job_id"] = job_id
                else:
                    fields["job_id"] = None

                CurrentAffair.objects.create(pk=pk, **fields)
                created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete. Created: {created}, "
                f"Skipped existing IDs: {skipped}"
            )
        )
