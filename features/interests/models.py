from django.db import models


class DisabledGroup(models.Model):
    """Một nhóm phân loại người dùng đã tắt (F-016). Nhóm không có dòng ở đây là đang bật.

    Chỉ lưu mã nhóm của `categories.toml` (không khoá ngoại: bộ nhóm nằm ở file). Tắt nhóm không xoá
    dữ liệu nào: nhãn và repo vẫn còn, chỉ bị ẩn mặc định ở trang.
    """

    class Axis(models.TextChoices):
        AUDIENCE = "audience", "Dành cho ai"
        ASPECTS = "aspects", "Làm được gì"

    axis = models.CharField("Lớp", max_length=10, choices=Axis.choices)
    code = models.CharField("Mã nhóm", max_length=40)
    disabled_at = models.DateTimeField("Tắt lúc", auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["axis", "code"], name="interests_unique_disabled")
        ]
        ordering = ["axis", "code"]
        verbose_name = "nhóm đã tắt"
        verbose_name_plural = "nhóm đã tắt"

    def __str__(self) -> str:
        return f"{self.axis}={self.code}"
