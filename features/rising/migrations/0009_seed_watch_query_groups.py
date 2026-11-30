from django.db import migrations

# Gắn sẵn truy vấn theo dõi với nhóm theo nhãn "Mảng" (thiết kế F-016 mục 2.4, chủ dự án duyệt
# 2026-11-29). Nhãn không có trong bảng (truy vấn chủ dự án tự thêm) thì không gắn: luôn chạy.
GROUPS_BY_LABEL = {
    "AI Agent": [("aspects", "agent")],
    "Vibe code": [("aspects", "devtools"), ("audience", "developer")],
    "Video AI": [("aspects", "video"), ("audience", "creator")],
    "Ảnh AI": [("aspects", "image"), ("audience", "creator")],
    "Marketing": [("audience", "marketer")],
    "Doanh nghiệp một người": [("audience", "business")],
    "Trung Quốc · AI Agent": [("aspects", "agent")],
    "Trung Quốc · Video AI": [("aspects", "video"), ("audience", "creator")],
    "Trung Quốc · Marketing": [("audience", "marketer"), ("aspects", "social")],
    "Trung Quốc · Công cụ làm việc": [("aspects", "productivity")],
}


def seed_watch_query_groups(apps, schema_editor):
    """Gắn nhóm cho truy vấn chưa gắn nhóm nào; truy vấn đã có nhóm thì giữ nguyên."""
    WatchQuery = apps.get_model("rising", "WatchQuery")
    WatchQueryGroup = apps.get_model("rising", "WatchQueryGroup")
    for watch in WatchQuery.objects.all():
        pairs = GROUPS_BY_LABEL.get(watch.label)
        if not pairs or WatchQueryGroup.objects.filter(watch_query=watch).exists():
            continue
        WatchQueryGroup.objects.bulk_create(
            [WatchQueryGroup(watch_query=watch, axis=axis, code=code) for axis, code in pairs]
        )


class Migration(migrations.Migration):

    dependencies = [
        ('rising', '0008_watch_query_group'),
    ]

    operations = [
        # Lùi migration không xoá gì riêng: lùi tiếp 0008 thì bảng bị bỏ cùng dữ liệu.
        migrations.RunPython(seed_watch_query_groups, migrations.RunPython.noop),
    ]
