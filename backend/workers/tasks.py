from backend.workers.celery_app import celery_app
from backend.pipeline_runner import run_pipeline

@celery_app.task(name="process_region_task", bind=True)
def process_region_task(self, job_id: str):
    """
    Celery background task for 3D terrain region generation pipeline.
    """
    return run_pipeline(job_id)
