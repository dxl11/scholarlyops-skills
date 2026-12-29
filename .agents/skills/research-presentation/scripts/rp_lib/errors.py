"""Unified exception types for research-presentation."""

from __future__ import annotations


class ResearchPresentationError(Exception):
    """Skill 统一异常。

    Args:
        message: 人类可读错误说明。
        code: 机器可读错误码。
        details: 可选附加信息。
    """

    def __init__(
        self,
        message: str,
        code: str = "RP_ERROR",
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}

    def to_dict(self) -> dict:
        """序列化为可写入报告的字典。

        Returns:
            含 code、message、details 的字典。
        """
        return {"code": self.code, "message": self.message, "details": self.details}
