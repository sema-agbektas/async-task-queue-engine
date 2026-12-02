from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from src.domain.enums.task_status import TaskStatus


@dataclass
class Task:
    """task entiysi projedeki iş birimlerini temsil eder"""
    
    title: str #görevin kısa başlığı
    user_id:UUID #görevi oluşturan kullanıcının benzersiz kimliği
    payload:dict[str,Any] #görevle ilgili teknik detaylar
    #otomatik olarak her göreve benzersiz bir UUID atar
    id: UUID = field(default_factory=uuid4)
    #oluşturlan her görev opending beklmede başlar
    status: TaskStatus = TaskStatus.PENDING
    #hata durmunda kaç kez tekrarladığını tutar
    retry_count:int=0
    #görevin sisteme kayıt edildiği tarih ve saati otomatik kaydeder
    created_at: datetime = field(default_factory=lambda:datetime.now(UTC))
    idempotency_key: str | None = None
    started_at:datetime | None=None
    request_id: str | None = None