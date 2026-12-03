"""Background workers so HTTP calls never block the Qt event loop."""

from __future__ import annotations

from typing import Any, Callable, Optional, Set

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

# Keep strong references to running workers. QThreadPool owns the C++ object,
# but the Python wrapper (and its signal object) must stay alive until done.
_ACTIVE_WORKERS: Set["Worker"] = set()


class WorkerSignals(QObject):
    success = Signal(object)
    error = Signal(str)
    finished = Signal()


class Worker(QRunnable):
    """Runs a callable in the global thread pool and reports through signals."""

    def __init__(self, fn: Callable[[], Any]):
        super().__init__()
        self.fn = fn
        self.signals = WorkerSignals()
        self.setAutoDelete(True)

    def run(self) -> None:  # noqa: D401
        try:
            result = self.fn()
        except Exception as exc:  # noqa: BLE001 - reported to the UI
            self.signals.error.emit(str(exc))
        else:
            self.signals.success.emit(result)
        finally:
            self.signals.finished.emit()


def _safe_call(callback: Callable, *args: Any) -> None:
    """Invoke a UI callback, ignoring it when its widget was already deleted."""
    try:
        callback(*args)
    except RuntimeError:
        # The receiving QWidget was destroyed while the worker was running.
        pass


def run_async(
    fn: Callable[[], Any],
    on_success: Optional[Callable[[Any], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_finished: Optional[Callable[[], None]] = None,
    pool: Optional[QThreadPool] = None,
) -> Worker:
    """Execute ``fn`` in the thread pool and connect optional callbacks."""
    worker = Worker(fn)
    if on_success is not None:
        worker.signals.success.connect(lambda value: _safe_call(on_success, value))
    if on_error is not None:
        worker.signals.error.connect(lambda message: _safe_call(on_error, message))
    if on_finished is not None:
        worker.signals.finished.connect(lambda: _safe_call(on_finished))
    worker.signals.finished.connect(lambda w=worker: _ACTIVE_WORKERS.discard(w))
    _ACTIVE_WORKERS.add(worker)
    (pool or QThreadPool.globalInstance()).start(worker)
    return worker
