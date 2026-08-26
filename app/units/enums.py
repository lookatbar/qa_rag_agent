from enum import Enum, IntEnum


class ErrCode(IntEnum):
    """
    错误码
    """

    SUCCESS = 0
    BUSINESS_ERROR = 1000


class DocumentStatus(Enum):
    """
    文档向量化处理状态
    """

    PENDIN = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"



