import concurrent.futures
import threading
import logging
import time
import uuid
from typing import Dict, Any, Callable, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class LLMTask:
    """Represents an LLM task with its status and result"""
    id: str
    status: str  # 'pending', 'running', 'completed', 'failed'
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Any = None
    error: Optional[str] = None
    progress: int = 0
    total: int = 100
    
    def to_dict(self):
        """Convert task to dictionary for API responses"""
        return {
            'id': self.id,
            'status': self.status,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'elapsed_seconds': (self.end_time - self.start_time).total_seconds() if (self.start_time and self.end_time) else None,
            'progress': self.progress,
            'total': self.total,
            'error': self.error
        }

class LLMThreadPoolManager:
    """Manages a thread pool for LLM operations"""
    
    def __init__(self, max_workers=5):
        """Initialize the thread pool manager"""
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
        self.tasks: Dict[str, LLMTask] = {}
        self.tasks_lock = threading.Lock()
        logger.info(f"Initialized LLM thread pool with {max_workers} workers")
    
    def submit_task(self, func: Callable, *args, **kwargs) -> str:
        """
        Submit a task to the thread pool
        
        Args:
            func: Function to execute
            *args, **kwargs: Arguments to pass to the function
            
        Returns:
            Task ID
        """
        task_id = str(uuid.uuid4())
        
        with self.tasks_lock:
            self.tasks[task_id] = LLMTask(id=task_id, status='pending')
        
        # Create a wrapper function that updates task status
        def task_wrapper():
            with self.tasks_lock:
                self.tasks[task_id].status = 'running'
                self.tasks[task_id].start_time = datetime.now()
            
            try:
                result = func(*args, **kwargs)
                
                with self.tasks_lock:
                    self.tasks[task_id].status = 'completed'
                    self.tasks[task_id].end_time = datetime.now()
                    self.tasks[task_id].result = result
                
                return result
            except Exception as e:
                logger.exception(f"Error in task {task_id}: {str(e)}")
                
                with self.tasks_lock:
                    self.tasks[task_id].status = 'failed'
                    self.tasks[task_id].end_time = datetime.now()
                    self.tasks[task_id].error = str(e)
                
                return None
        
        # Submit the wrapped task to the executor
        future = self.executor.submit(task_wrapper)
        
        # Return the task ID
        return task_id
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the status of a task
        
        Args:
            task_id: Task ID
            
        Returns:
            Task status dictionary or None if task not found
        """
        with self.tasks_lock:
            task = self.tasks.get(task_id)
            if task:
                return task.to_dict()
            return None
    
    def get_task_result(self, task_id: str) -> Optional[Any]:
        """
        Get the result of a completed task
        
        Args:
            task_id: Task ID
            
        Returns:
            Task result or None if task not found or not completed
        """
        with self.tasks_lock:
            task = self.tasks.get(task_id)
            if task and task.status == 'completed':
                return task.result
            return None
    
    def update_task_progress(self, task_id: str, progress: int, total: int = 100):
        """
        Update the progress of a task
        
        Args:
            task_id: Task ID
            progress: Current progress
            total: Total progress
        """
        with self.tasks_lock:
            task = self.tasks.get(task_id)
            if task:
                task.progress = progress
                task.total = total
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a task if it's still pending
        
        Args:
            task_id: Task ID
            
        Returns:
            True if task was cancelled, False otherwise
        """
        with self.tasks_lock:
            task = self.tasks.get(task_id)
            if task and task.status == 'pending':
                task.status = 'cancelled'
                task.end_time = datetime.now()
                return True
            return False
    
    def cleanup_old_tasks(self, max_age_hours=24):
        """
        Clean up old completed tasks
        
        Args:
            max_age_hours: Maximum age of tasks to keep in hours
        """
        now = datetime.now()
        with self.tasks_lock:
            to_remove = []
            for task_id, task in self.tasks.items():
                if task.end_time and (now - task.end_time).total_seconds() > max_age_hours * 3600:
                    to_remove.append(task_id)
            
            for task_id in to_remove:
                del self.tasks[task_id]
        
        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old tasks")
    
    def shutdown(self):
        """Shutdown the thread pool with proper cleanup"""
        logger.info("Shutting down LLM thread pool...")
        
        try:
            # Cancel all pending tasks
            with self.tasks_lock:
                cancelled_count = 0
                for task_id, task in self.tasks.items():
                    if task.status == 'pending' and hasattr(task, 'future') and task.future:
                        try:
                            task.future.cancel()
                            task.status = 'cancelled'
                            cancelled_count += 1
                        except Exception as e:
                            logger.warning(f"Failed to cancel task {task_id}: {e}")
                
                logger.info(f"Cancelled {cancelled_count} pending tasks")
            
            # Shutdown executor with timeout
            if hasattr(self, 'executor') and self.executor:
                self.executor.shutdown(wait=True, timeout=30)
                logger.info("LLM thread pool executor shut down successfully")
            
            logger.info("LLM thread pool shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during LLM thread pool shutdown: {e}")
            # Force shutdown even if there are errors
            if hasattr(self, 'executor') and self.executor:
                try:
                    self.executor.shutdown(wait=False)
                except:
                    pass

    def get_task(self, task_id):
        """Get a task by ID"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            # Add a check to ensure the future attribute exists
            if not hasattr(task, 'future'):
                self.logger.error(f"Task {task_id} has no future attribute")
                # Initialize it or return a default state
                task.future = None
            return task
        return None

# Create a global instance of the thread pool manager
llm_thread_pool = LLMThreadPoolManager() 
