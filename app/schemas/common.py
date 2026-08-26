
from pydantic import BaseModel

from app.units.enums import ErrCode


class ApiResponse(BaseModel):
    """
    API响应模型
    """
    code: int = ErrCode.SUCCESS.value
    msg: str = "success"
    data: dict = {}