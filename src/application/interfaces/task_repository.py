from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities.task import Task


class TaskRepository(ABC):
    """
    Görev (Task) veritabanı işlemleri için standart bir arayüz (interface) tanımlar.
    Bu sınıf doğrudan başlatılamaz; tüm metodlar alt sınıflar tarafından override edilmelidir.
    """
    @abstractmethod
    def save(self,task:Task):
        """
        Yeni bir görev kaydeder.
        :param task: Kaydedilecek olan Task varlığı (entity).
        """

    @abstractmethod
    def get_by_id(self, task_id:UUID):
        """
        ID üzerinden belirli bir görevi sorgular.
        :param task_id: Sorgulanacak görevin benzersiz UUID'si.
        :return: Bulunan Task nesnesini döner.
        """
    
    @abstractmethod
    def update(self,task:Task):
        """
        Mevcut bir görevin bilgilerini günceller.
        :param task: Güncel bilgileri içeren Task nesnesi.
        """

    @abstractmethod
    def delete(self,task_id:UUID):
        """
        Bir görevi sistemden tamamen siler.
        :param task_id: Silinecek görevin benzersiz UUID'si.
        """
    @abstractmethod
    def get_all(self):
      """Tüm görevleri listeler."""

    @abstractmethod
    def get_by_user_id(self,user_id:UUID, limit: int = 20, offset: int = 0):
        """
        Belirli bir kullanıcıya ait tüm görevleri listeler.
        :param user_id: Görevleri listelenecek kullanıcının UUID'si.
        """

    @abstractmethod
    async def get_by_idempotency_key(self,idempotency_key: str) -> Task|None:
     pass

    @abstractmethod
    async def claim_task(self,task_id:UUID) -> bool:
       pass

    @abstractmethod
    async def finish_task(self,task_id:UUID, new_status:str) -> bool:
       pass
    @abstractmethod
    async def mark_retrying(self, task_id: UUID, retry_count: int) -> bool:
       pass
    @abstractmethod
    async def recover_stuck_tasks(self,timeout_seconds:int,max_retries:int) -> list[UUID]:
       pass
    @abstractmethod
    async def fail_stuck_tasks(self, timeout_seconds: int, max_retries: int) -> list[UUID]:
       pass

    
    