from django.apps import AppConfig


class ScoringConfig(AppConfig):
    name = "features.scoring"
    label = "scoring"
    verbose_name = "Chấm điểm"

    def ready(self) -> None:
        # Chỉ đăng ký bước kiểm `manage.py check`; không chạy việc nền nào ở đây.
        from features.scoring import checks  # noqa: F401
