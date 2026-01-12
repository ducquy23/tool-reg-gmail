"""
Worker manager for handling multi-threaded registration tasks.
"""
import threading
import time
from queue import Queue
from typing import Dict, Optional, Callable
from core.registration_service import RegistrationService
from core.mock_services import MockSession
from core.proxy_handler import ProxyHandler


class RegistrationWorker(threading.Thread):
    """Worker thread for a single registration task."""
    
    def __init__(self, task_id: int, data: Dict, use_proxy: bool, 
                 proxy_handler: Optional[ProxyHandler],
                 callback: Callable):
        super().__init__()
        self.task_id = task_id
        self.data = data
        self.use_proxy = use_proxy
        self.proxy_handler = proxy_handler
        self.callback = callback
        self.session = None
        self.service = None
        self.is_running = True
        self.daemon = True
    
    def run(self):
        """Execute the registration task."""
        try:
            print(f"Worker {self.task_id} starting registration for {self.data.get('username', 'unknown')}")
            # Create isolated session for this task
            self.session = MockSession()
            self.service = RegistrationService(self.session, self.proxy_handler)
            
            # Execute registration
            result = self.service.register(self.data, self.use_proxy)
            
            print(f"Worker {self.task_id} completed, success: {result.get('success')}, message: {result.get('message')}")
            
            # Callback with result
            if self.callback:
                try:
                    self.callback(self.task_id, result)
                    print(f"Worker {self.task_id} callback executed")
                except Exception as e:
                    print(f"Error in callback for task {self.task_id}: {e}")
                    import traceback
                    traceback.print_exc()
        
        except Exception as e:
            print(f"Exception in worker {self.task_id}: {e}")
            import traceback
            traceback.print_exc()
            if self.callback:
                try:
                    self.callback(self.task_id, {
                        "success": False,
                        "message": f"Error: {str(e)}",
                        "steps": [],
                        "session_id": None
                    })
                except Exception as callback_error:
                    print(f"Error in error callback: {callback_error}")
        
        finally:
            # Cleanup session
            if self.session:
                self.session.clear()
                self.session = None
            print(f"Worker {self.task_id} finished")
    
    def stop(self):
        """Stop the worker (graceful shutdown)."""
        self.is_running = False


class WorkerManager:
    """Manages multiple registration workers."""
    
    def __init__(self, max_workers: int = 5):
        self.max_workers = max_workers
        self.workers: Dict[int, RegistrationWorker] = {}
        self.proxy_handler = ProxyHandler()
        self.task_counter = 0
        self.completed_tasks = 0
        self.failed_tasks = 0
        self.lock = threading.Lock()
        self.is_running = False
    
    def add_proxy(self, proxy_string: str):
        """Add a proxy to the handler."""
        self.proxy_handler.add_proxy(proxy_string)
    
    def load_proxies(self, proxies: list):
        """Load multiple proxies."""
        self.proxy_handler.load_proxies_from_list(proxies)
    
    def start_task(self, data: Dict, use_proxy: bool, callback: Callable) -> int:
        """
        Start a new registration task.
        Returns task_id.
        """
        with self.lock:
            self.task_counter += 1
            task_id = self.task_counter
        
        worker = RegistrationWorker(
            task_id=task_id,
            data=data,
            use_proxy=use_proxy,
            proxy_handler=self.proxy_handler if use_proxy else None,
            callback=lambda tid, result: self._task_complete(tid, result, callback)
        )
        
        with self.lock:
            self.workers[task_id] = worker
            self.is_running = True
        
        worker.start()
        return task_id
    
    def _task_complete(self, task_id: int, result: Dict, callback: Callable):
        """Handle task completion."""
        with self.lock:
            if result["success"]:
                self.completed_tasks += 1
            else:
                self.failed_tasks += 1
            
            if task_id in self.workers:
                del self.workers[task_id]
        
        # Call user callback
        if callback:
            callback(task_id, result)
    
    def stop_all(self):
        """Stop all running workers."""
        with self.lock:
            self.is_running = False
            workers_to_stop = list(self.workers.values())
        
        for worker in workers_to_stop:
            worker.stop()
            worker.join(timeout=2.0)
        
        with self.lock:
            self.workers.clear()
    
    def get_stats(self) -> Dict:
        """Get current statistics."""
        with self.lock:
            return {
                "total": self.task_counter,
                "completed": self.completed_tasks,
                "failed": self.failed_tasks,
                "running": len(self.workers),
                "is_running": self.is_running
            }
    
    def reset_stats(self):
        """Reset statistics."""
        with self.lock:
            self.task_counter = 0
            self.completed_tasks = 0
            self.failed_tasks = 0
