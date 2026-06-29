"""ThreadPoolExecutor wrapper with progress callbacks and graceful shutdown."""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from typing import Any, Callable, TypeVar

from loguru import logger

from src.utils.config import get

T = TypeVar("T")
R = TypeVar("R")


class ThreadPoolManager:
    """Managed thread pool for parallel file operations."""

    def __init__(self, max_workers: int | None = None):
        self.max_workers = max_workers or get("threading.max_workers", 8)
        self._pool: ThreadPoolExecutor | None = None
        self._active = False

    @property
    def pool(self) -> ThreadPoolExecutor:
        if self._pool is None or not self._active:
            self._pool = ThreadPoolExecutor(
                max_workers=self.max_workers,
                thread_name_prefix="ai-fm",
            )
            self._active = True
        return self._pool

    def submit(self, fn: Callable[..., R], *args: Any, **kwargs: Any) -> Future[R]:
        """Submit a single task to the pool."""
        return self.pool.submit(fn, *args, **kwargs)

    def map_parallel(
        self,
        fn: Callable[[T], R],
        items: list[T],
        progress_callback: Callable[[int, int, R | None], None] | None = None,
    ) -> list[R]:
        """Run fn on each item in parallel, collecting results.

        Args:
            fn: Function to apply to each item.
            items: List of inputs.
            progress_callback: Optional callback(completed, total, latest_result).

        Returns:
            List of results in order of completion.
        """
        if not items:
            return []

        total = len(items)
        results: list[R] = []
        futures: dict[Future[R], int] = {}

        for idx, item in enumerate(items):
            future = self.pool.submit(fn, item)
            futures[future] = idx

        completed = 0
        for future in as_completed(futures):
            try:
                result = future.result()
                results.append(result)
                completed += 1
                if progress_callback:
                    progress_callback(completed, total, result)
            except Exception as e:
                completed += 1
                logger.warning("Parallel task failed: {}", e)
                if progress_callback:
                    progress_callback(completed, total, None)

        return results

    def submit_batch(
        self,
        tasks: list[tuple[Callable, tuple]],
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> list[Any]:
        """Submit heterogeneous tasks (different functions) in parallel.

        Args:
            tasks: List of (function, args_tuple) pairs.
            progress_callback: Optional callback(completed, total).

        Returns:
            List of results in completion order.
        """
        if not tasks:
            return []

        total = len(tasks)
        results: list[Any] = []
        futures: list[Future] = []

        for fn, args in tasks:
            futures.append(self.pool.submit(fn, *args))

        completed = 0
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as e:
                logger.warning("Batch task failed: {}", e)
                results.append(None)
            completed += 1
            if progress_callback:
                progress_callback(completed, total)

        return results

    def shutdown(self, wait: bool = True) -> None:
        """Gracefully shutdown the thread pool."""
        if self._pool and self._active:
            logger.info("Shutting down thread pool (wait={})", wait)
            self._pool.shutdown(wait=wait)
            self._active = False
            self._pool = None
