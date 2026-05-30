"""
文件入库异步任务 ORM 与 Pydantic 模式。

表：file_tasks
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base

TaskStatus = Literal["pending", "processing", "success", "failed"]


class FileTask(Base):
    """文件处理任务表。"""

    __tablename__ = "file_tasks"
                                                          #primary_key = True是主键的意思，作为唯一标识，然后开自增，见到那说明就是给行号列数字
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)           #真正定义成属性的内容是mapped_column(),Mapped只是类型注解，但两者必须配合使用共同定义成一个属性，mapped_column决定数据库中一个列的描述/配置
    task_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)    #这里unique是确保task_id绝对不会重复，是一种约束，毕竟来自随机数uuid，index=True即使可以通过这个来搜索，相当于过滤，这样就不用扫描整个表了
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    # 磁盘路径，供 Celery Worker 异步读取（阶段五必需）
    saved_path: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)                                   #这里头但凡带了Mapped也就是24-37行全都是属性。
    num_chunks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class FileTaskRead(BaseModel):
    """任务状态查询响应。"""

    model_config = ConfigDict(from_attributes=True)
  
    task_id: str
    filename: str
    status: str
    error_message: str | None = None
    num_chunks: int = 0
    created_at: datetime
    finished_at: datetime | None = None


class UploadTaskResponse(BaseModel):
    """单文件异步上传响应。"""

    task_id: str = Field(..., description="任务 ID，用于轮询 /api/task/{task_id}")


class BatchUploadTaskItem(BaseModel):
    """批量上传中单文件的任务信息。"""

    filename: str
    task_id: str | None = None
    status: Literal["queued", "failed"] = "queued"
    error: str | None = None


class BatchUploadTaskResponse(BaseModel):
    """批量异步上传响应：每个文件一个 task_id。"""

    total: int
    queued_count: int
    failed_count: int
    tasks: list[BatchUploadTaskItem] = Field(
        ...,
        description="已入队任务列表，请用 GET /api/task/{task_id} 分别轮询",
    )


class TaskStatusResponse(BaseModel):
    """任务状态（兼容规范字段 + 扩展信息）。"""

    status: str
    task_id: str | None = None
    filename: str | None = None
    error_message: str | None = None
    num_chunks: int | None = None
    created_at: datetime | None = None
    finished_at: datetime | None = None
