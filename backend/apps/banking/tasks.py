from celery import shared_task
from apps.banking.services.matcher import run_auto_matching_for_batch


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def run_auto_matching_task(self, batch_id: str) -> int:
    """Run asynchronous reconciliation candidate scoring for an imported CSV batch."""
    return run_auto_matching_for_batch(batch_id)
