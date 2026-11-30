from prometheus_client import Counter, Gauge, Histogram

TASKS_COMPLETED= Counter("tasks_completed_total","Total number of tasks completed")
TASKS_RETRIED= Counter("tasks_retried_total","Total number of tasks retried")
TASKS_DEAD_LETTERED= Counter("tasks_dead_lettered_total","Total number of tasks dead lettered")

TASK_DURATION=Histogram(
    "task_duration_seconds",
    "Duration of task processing in seconds",
    buckets=(0.5,1,2,3,5,10,30),
)

QUEUE_DEPTH=Gauge("queue_depth","Current depth of the task queue",["queue"])
TASKS_CREATED = Counter("tasks_created_total", "Oluşturulan task sayısı")