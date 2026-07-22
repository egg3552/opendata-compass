from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from compass.services.datahub.ingestion import DataHubIngestionError, ingest_datasets
from compass.services.importers import IMPORTERS
from compass.services.importers.catalogues import PortalUnavailable


class Command(BaseCommand):
    help = "Collect public-dataset metadata and ingest it into DataHub"

    def add_arguments(self, parser):
        parser.add_argument("--source", choices=sorted(IMPORTERS), default="fixtures")
        parser.add_argument("--limit", type=int, default=50)
        parser.add_argument(
            "--dry-run", action="store_true", help="Validate and count without writing to DataHub"
        )

    def handle(self, *args, **options):
        try:
            datasets = IMPORTERS[options["source"]](limit=options["limit"]).collect()
        except (PortalUnavailable, ValueError, OSError) as exc:
            raise CommandError(str(exc)) from exc
        if options["dry_run"]:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Validated {len(datasets)} dataset records; no DataHub writes made."
                )
            )
            return
        try:
            count = ingest_datasets(
                datasets,
                gms_url=settings.DATAHUB_GMS_URL,
                token=settings.DATAHUB_GMS_TOKEN,
                timeout=settings.EXTERNAL_REQUEST_TIMEOUT,
            )
        except DataHubIngestionError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Ingested {count} datasets into DataHub."))
