from django.db import models

from features.catalog.models import Repository


class RepoClassification(models.Model):
    """Lần phân loại gần nhất của một repo: lý do, model, phiên bản — để kiểm lại và gọi lại.

    `fingerprint` là dấu vân tay của đầu vào (mô tả, topics, ngôn ngữ): đổi thì phân loại lại.
    `source` nói nhãn do AI hay do luật từ khoá gắn (F-013): luật không bao giờ ghi đè dòng của AI.
    """

    class Source(models.TextChoices):
        AI = "ai", "AI"
        RULE = "rule", "Luật từ khoá"

    repository = models.OneToOneField(
        Repository, on_delete=models.CASCADE, related_name="classification"
    )
    reason = models.CharField("Từ khoá khiến AI xếp như vậy", max_length=200, blank=True)
    model = models.CharField("Model AI", max_length=100)
    prompt_version = models.PositiveSmallIntegerField("Phiên bản prompt")
    taxonomy_version = models.PositiveSmallIntegerField("Phiên bản bộ nhóm")
    fingerprint = models.CharField("Dấu vân tay đầu vào", max_length=64)
    classified_at = models.DateTimeField("Phân loại lúc")
    # Lần gần nhất đã kiểm dấu vân tay (repo được quét lại sau mốc này thì xét lại mô tả có đổi).
    checked_at = models.DateTimeField("Kiểm dấu vân tay lúc", null=True, blank=True)
    source = models.CharField(
        "Nguồn nhãn", max_length=10, choices=Source.choices, default=Source.AI
    )
    # `version` của keywords.toml lúc luật gắn nhãn (0 với dòng do AI gắn).
    rules_version = models.PositiveSmallIntegerField("Phiên bản bộ từ khoá", default=0)

    class Meta:
        verbose_name = "phân loại repo"
        verbose_name_plural = "phân loại repo"

    def __str__(self) -> str:
        return str(self.repository)


class RepoLabel(models.Model):
    """Một nhãn của một repo (mỗi nhãn một dòng: lọc HOẶC trong lớp, VÀ giữa hai lớp bằng CSDL)."""

    class Axis(models.TextChoices):
        AUDIENCE = "audience", "Dành cho ai"
        ASPECTS = "aspects", "Làm được gì"

    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name="labels")
    axis = models.CharField("Lớp", max_length=10, choices=Axis.choices)
    code = models.CharField("Mã nhóm", max_length=40)
    # F-016 gói C: nhãn của nhóm riêng do người dùng thêm. Gắn cộng thêm, nguồn riêng: AI hay luật
    # gốc gắn lại nhãn của repo thì không xoá dòng có `custom=True`.
    custom = models.BooleanField("Nhãn nhóm riêng", default=False, db_index=True)
    note = models.CharField("Lý do (nhóm riêng)", max_length=200, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["repository", "axis", "code"], name="taxonomy_unique_label"
            )
        ]
        indexes = [models.Index(fields=["axis", "code"], name="taxonomy_label_code_idx")]
        verbose_name = "nhãn repo"
        verbose_name_plural = "nhãn repo"

    def __str__(self) -> str:
        return f"{self.repository_id}: {self.axis}={self.code}"


class ClassifyMiss(models.Model):
    """Repo AI chưa phân loại được (bỏ sót, hoặc bị từ chối kể cả khi gửi riêng một mình).

    Gặp từ `MAX_MISSES` lần thì tạm bỏ qua một thời gian: với `temperature=0`, repo đã hỏng thì gần
    như lần nào cũng hỏng — gọi lại chỉ tốn lượt. Phân loại được thì xoá dòng này.
    """

    repository = models.OneToOneField(
        Repository, on_delete=models.CASCADE, related_name="classify_miss"
    )
    misses = models.PositiveSmallIntegerField("Số lần AI không phân loại được", default=0)
    last_missed_at = models.DateTimeField("Lần gần nhất")
    reason = models.CharField("Lý do gần nhất", max_length=300, blank=True, default="")

    class Meta:
        verbose_name = "repo AI chưa phân loại được"
        verbose_name_plural = "repo AI chưa phân loại được"

    def __str__(self) -> str:
        return f"{self.repository_id}: {self.misses} lần"


class ClassifyRun(models.Model):
    """Một lần phân loại (trong lượt hằng ngày, việc nền phân loại dần, hoặc lệnh `classify`).

    Ghi số lượt gọi và token đã tiêu (nguyên tắc 3). `heartbeat_at` cho biết lần đó còn sống: hai
    lần phân loại không được chạy cùng lúc (gọi trùng, tốn gấp đôi).
    """

    class Origin(models.TextChoices):
        DAILY = "daily", "Lượt hằng ngày"
        BACKLOG = "backlog", "Phân loại dần kho"
        COMMAND = "command", "Lệnh classify"

    class Status(models.TextChoices):
        RUNNING = "running", "Đang chạy"
        DONE = "done", "Xong"
        FAILED = "failed", "Bị ngắt"

    origin = models.CharField("Nguồn", max_length=10, choices=Origin.choices)
    status = models.CharField(
        "Trạng thái", max_length=10, choices=Status.choices, default=Status.RUNNING
    )
    started_at = models.DateTimeField("Bắt đầu", auto_now_add=True)
    heartbeat_at = models.DateTimeField("Nhịp sống gần nhất", auto_now_add=True)
    finished_at = models.DateTimeField("Kết thúc", null=True, blank=True)
    calls_used = models.PositiveIntegerField("Lượt gọi AI", default=0)
    prompt_tokens = models.PositiveIntegerField("Token vào", default=0)
    completion_tokens = models.PositiveIntegerField("Token ra", default=0)
    classified_count = models.PositiveIntegerField("Repo đã phân loại", default=0)
    error = models.TextField("Lý do ngắt hoặc lỗi", blank=True, default="")

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "lần phân loại"
        verbose_name_plural = "lần phân loại"

    def __str__(self) -> str:
        return f"Phân loại #{self.pk} ({self.get_origin_display()}, {self.get_status_display()})"


class CustomGroup(models.Model):
    """Nhóm riêng người dùng thêm ở lớp "Làm được gì" (F-016 gói C). Nhãn do luật từ khoá gắn.

    Mã `u_<số>` tự sinh từ khoá chính (không dùng lại sau khi xoá). Không bao giờ gửi cho AI và
    không đổi `version` của `categories.toml`.
    """

    code = models.CharField("Mã nhóm", max_length=40, unique=True)
    name = models.CharField("Tên nhóm", max_length=60)
    strong = models.JSONField("Từ khoá mạnh", default=list)
    weak = models.JSONField("Từ khoá yếu", default=list)
    created_at = models.DateTimeField("Thêm lúc", auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = "nhóm riêng"
        verbose_name_plural = "nhóm riêng"

    def __str__(self) -> str:
        return f"{self.code}: {self.name}"


class CustomLabelState(models.Model):
    """Dấu băm của bộ nhóm riêng lúc gắn nhãn gần nhất: khác dấu hiện tại thì việc nền gắn lại."""

    signature = models.CharField("Dấu băm bộ nhóm riêng", max_length=64)
    applied_at = models.DateTimeField("Gắn nhãn lúc")

    class Meta:
        verbose_name = "lần gắn nhãn nhóm riêng"
        verbose_name_plural = "lần gắn nhãn nhóm riêng"

    def __str__(self) -> str:
        return self.signature[:12]
