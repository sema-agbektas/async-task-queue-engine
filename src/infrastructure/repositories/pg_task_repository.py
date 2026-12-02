from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.interfaces.task_repository import TaskRepository
from src.domain.entities.task import Task
from src.infrastructure.database.models import TaskModel


class PostgreSQLTaskRepository(TaskRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, task: Task):
        db_task = TaskModel(
            id=task.id,
            title=task.title,
            status=task.status,
            user_id=task.user_id,
            retry_count=task.retry_count,
            created_at=task.created_at,
            payload=task.payload,
            idempotency_key=task.idempotency_key,
            started_at=task.started_at,
            request_id=task.request_id,
        )
        self.session.add(db_task)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise

    async def get_by_id(self, task_id: UUID):
        result = await self.session.execute(select(TaskModel).where(TaskModel.id == task_id))
        return result.scalar_one_or_none()

    async def update(self, task: Task):
        db_task = await self.get_by_id(task.id)
        db_task.status = task.status
        db_task.retry_count = task.retry_count
        db_task.payload = task.payload
        await self.session.commit()

    async def delete(self, task_id: UUID):
        db_task = await self.get_by_id(task_id)
        await self.session.delete(db_task)
        await self.session.commit()

    async def get_all(self):
        result = await self.session.execute(select(TaskModel))
        return result.scalars().all()

    async def get_by_user_id(self, user_id: UUID, limit: int = 20, offset: int = 0):
        result = await self.session.execute(
            select(TaskModel).where(TaskModel.user_id == user_id).limit(limit).offset(offset)
        )
        return result.scalars().all()

    async def get_by_idempotency_key(self, idempotency_key: str):
        result = await self.session.execute(select(TaskModel).where(TaskModel.idempotency_key == idempotency_key))
        return result.scalar_one_or_none()

    async def claim_task(self, task_id: UUID) -> bool:
        result = await self.session.execute(
            update(TaskModel)
            .where(TaskModel.id == task_id, TaskModel.status.in_(["pending", "retrying"]))
            .values(status="running",started_at=datetime.now(UTC))
        )
        await self.session.commit()
        return result.rowcount > 0

    async def finish_task(self, task_id:UUID, new_status:str)->bool:
        stmt=(
            update(TaskModel)
            .where(TaskModel.id==task_id,TaskModel.status=="running")
            .values(status=new_status)
        )
        result=await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount>0

    async def mark_retrying(self, task_id: UUID, retry_count: int) -> bool:
      stmt = (
        update(TaskModel)
        .where(TaskModel.id == task_id, TaskModel.status == "running")
        .values(status="retrying", retry_count=retry_count)
      )
      result = await self.session.execute(stmt)
      await self.session.commit()
      return result.rowcount > 0

    async def recover_stuck_tasks(self, timeout_seconds: int, max_retries: int) -> list[UUID]:
        threshold = datetime.now(UTC) - timedelta(seconds=timeout_seconds)
        stmt = (
            update(TaskModel)
            .where(
                TaskModel.status == "running",
                TaskModel.started_at <threshold,
                TaskModel.retry_count < max_retries,
            )
            .values(status="retrying", retry_count=TaskModel.retry_count + 1)
            .returning(TaskModel.id)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return [row[0] for row in result.all()]
    
    async def fail_stuck_tasks(self, timeout_seconds: int, max_retries: int) -> list[UUID]:
        threshold = datetime.now(UTC) - timedelta(seconds=timeout_seconds)
        stmt = (
            update(TaskModel)
            .where(
                TaskModel.status == "running",
                TaskModel.started_at < threshold,
                TaskModel.retry_count >= max_retries,
            )
            .values(status="failed")
            .returning(TaskModel.id)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return [row[0] for row in result.all()]

    