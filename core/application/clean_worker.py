"""Submit CPU work to an executor; collect results on the owning thread."""
from dataclasses import dataclass
from core.application.clean_session import StaleResult
from core.engines.opencv_cpu import clean_crop

@dataclass
class CleanJob:
    request: object
    future: object
    session: object
    cancelled: bool = False
    collected: bool = False

class CleanWorker:
    def __init__(self, executor):
        self._executor = executor

    def submit(self, session):
        request = session.start_clean()
        future = self._executor.submit(clean_crop, request.image.copy(), request.mask.copy())
        return CleanJob(request, future, session)

    def cancel(self, job):
        job.cancelled = True
        if hasattr(job.session, 'cancel_clean'):
            job.session.cancel_clean(job.request)
        return job.future.cancel()

    def collect(self, session, job):
        if job.cancelled or job.collected:
            raise StaleResult('CANCELLED or already collected')
        if not job.future.done():
            raise RuntimeError('Job is still running')
        job.collected = True
        bbox, rgb = job.future.result()
        session.accept_clean(job.request, bbox, rgb)
