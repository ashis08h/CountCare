from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from email_marketing.models import (
    EmailCampaignRun,
    EmailDeliveryLog,
)
from email_marketing.services.execution import (
    process_campaign_run,
)


class Command(BaseCommand):
    help = "Retry failed email deliveries and recover interrupted deliveries."

    def add_arguments(self, parser):
        parser.add_argument(
            "--max-attempts",
            type=int,
            default=3,
            help="Maximum total attempts per email.",
        )
        parser.add_argument(
            "--stale-minutes",
            type=int,
            default=15,
            help="Minutes after which a SENDING delivery is considered stale.",
        )

    def handle(self, *args, **options):
        max_attempts = options["max_attempts"]
        stale_minutes = options["stale_minutes"]

        if max_attempts < 1 or stale_minutes < 1:
            self.stderr.write(
                self.style.ERROR(
                    "Both max-attempts and stale-minutes must be at least 1."
                )
            )
            return

        stale_before = timezone.now() - timedelta(
            minutes=stale_minutes
        )

        # Recover deliveries that were left in SENDING.
        # These are marked FAILED first because the process may have
        # stopped after the email provider accepted the email.
        with transaction.atomic():
            stale_logs = EmailDeliveryLog.objects.filter(
                status=EmailDeliveryLog.Status.SENDING,
                updated_at__lt=stale_before,
            )

            stale_count = stale_logs.update(
                status=EmailDeliveryLog.Status.FAILED,
                error_message=(
                    "Delivery process was interrupted. The email provider "
                    "may already have accepted this email; retrying can "
                    "result in a duplicate."
                ),
            )

        self.stdout.write(
            f"Recovered {stale_count} stale delivery record(s)."
        )

        # Select failed records that are still eligible for retry.
        retry_logs = list(
            EmailDeliveryLog.objects.filter(
                status=EmailDeliveryLog.Status.FAILED,
                attempt_count__lt=max_attempts,
                campaign_run__status__in=[
                    EmailCampaignRun.Status.RUNNING,
                    EmailCampaignRun.Status.PARTIAL,
                    EmailCampaignRun.Status.FAILED,
                ],
            ).values_list("id", "campaign_run_id")
        )

        affected_run_ids = set()

        for log_id, run_id in retry_logs:
            with transaction.atomic():
                log = (
                    EmailDeliveryLog.objects
                    .select_for_update()
                    .filter(
                        id=log_id,
                        status=EmailDeliveryLog.Status.FAILED,
                        attempt_count__lt=max_attempts,
                    )
                    .first()
                )

                if not log:
                    continue

                if log.recipient.is_unsubscribed:
                    log.status = EmailDeliveryLog.Status.SKIPPED
                    log.error_message = "Recipient has unsubscribed."
                    log.save(
                        update_fields=[
                            "status",
                            "error_message",
                            "updated_at",
                        ]
                    )
                    affected_run_ids.add(run_id)
                    continue

                log.status = EmailDeliveryLog.Status.PENDING
                log.error_message = ""
                log.save(
                    update_fields=[
                        "status",
                        "error_message",
                        "updated_at",
                    ]
                )

            affected_run_ids.add(run_id)

        self.stdout.write(
            f"Queued {len(retry_logs)} eligible failed delivery record(s)."
        )

        # Process each affected run. The execution service sends PENDING
        # records and recalculates the run's final status.
        for run_id in affected_run_ids:
            try:
                run = process_campaign_run(run_id)

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Run {run.id}: {run.status}; "
                        f"sent={run.sent_count}, "
                        f"failed={run.failed_count}, "
                        f"skipped={run.skipped_count}"
                    )
                )

            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(
                        f"Could not retry run {run_id}: {exc}"
                    )
                )

        self.stdout.write(
            self.style.SUCCESS("Email delivery retry process finished.")
        )