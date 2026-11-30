import threading
import time
from service import NoShowService


class NoShowScheduler:
    """简单后台线程：每 60 秒执行一次爽约检测"""
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, app=None, interval=60):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, app=None, interval=60):
        if self._initialized:
            return
        self.app = app
        self.interval = interval
        self.thread = None
        self._stop_event = threading.Event()
        self._initialized = True

    def _run(self):
        while not self._stop_event.is_set():
            try:
                if self.app:
                    with self.app.app_context():
                        count = NoShowService.check()
                        if count:
                            self.app.logger.info(f'爽约检测完成，标记 {count} 条记录')
                else:
                    count = NoShowService.check()
            except Exception as e:
                if self.app:
                    self.app.logger.error(f'爽约检测异常: {e}')
            # 等待 interval 秒，但可被提前停止
            self._stop_event.wait(self.interval)

    def start(self):
        if self.thread is None or not self.thread.is_alive():
            self._stop_event.clear()
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

    def stop(self):
        self._stop_event.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)
