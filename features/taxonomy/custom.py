"""Nhóm riêng của người dùng ở lớp "Làm được gì" (F-016 gói C). Gọi qua `services.py`.

Thiết kế `docs/designs/2026-11-29-f016-ho-so-quan-tam.md` mục 2.6:
- Mã `u_<số>` tự sinh, tên không trùng nhóm gốc (cả hai lớp) hay nhóm riêng khác.
- Nhãn do luật từ khoá gắn (cùng cách khớp của luật gốc: một từ mạnh hoặc hai từ yếu), gắn cho MỌI
  repo kể cả repo có nhãn AI; dòng nhãn có `custom=True` nên AI / luật gốc gắn lại không xoá nó.
- Nhóm riêng không gửi cho AI, không đổi `version` của `categories.toml`.
- Lưu nhóm không gắn nhãn ngay (cả kho mất vài giây đến chục giây): việc định kỳ nhặt khi dấu băm
  bộ nhóm riêng đổi; lượt hằng ngày gắn lại cho cả kho để repo mới vào kho cũng có nhãn.
"""

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from features.catalog.models import Repository
from features.taxonomy.categories import AXES, Category, Taxonomy, load_taxonomy
from features.taxonomy.keywords import GroupKeywords
from features.taxonomy.models import CustomGroup, CustomLabelState, RepoLabel
from features.taxonomy.prompt import RepoForPrompt
from features.taxonomy.rules import ASPECT_MIN_POINTS, match_group

MAX_NAME = 60
MAX_WORD = 40
MAX_WORDS = 30
CUSTOM_HINT = "Nhóm riêng của bạn (gắn bằng từ khoá)"
_BATCH = 500


@dataclass(frozen=True, slots=True)
class CustomOutcome:
    labelled: int  # nhãn nhóm riêng mới gắn
    removed: int  # nhãn nhóm riêng gỡ vì repo không còn khớp / nhóm đã đổi


@dataclass(frozen=True, slots=True)
class PreviewRepo:
    full_name: str
    stars: int
    keywords: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Preview:
    count: int
    examples: tuple[PreviewRepo, ...]


def custom_groups() -> list[CustomGroup]:
    return list(CustomGroup.objects.all())


def all_groups() -> Taxonomy:
    """Bộ nhóm để HIỂN THỊ và LỌC: bộ nhóm gốc + nhóm riêng nối cuối lớp "Làm được gì" (1 câu)."""
    base = load_taxonomy()
    extra = tuple(
        Category(code=code, name=name, hint=CUSTOM_HINT)
        for code, name in CustomGroup.objects.values_list("code", "name")
    )
    return Taxonomy(version=base.version, audience=base.audience, aspects=(*base.aspects, *extra))


def is_custom_code(code: str) -> bool:
    return code.startswith("u_")


def add_custom_group(name: str, *, strong: Sequence[str], weak: Sequence[str]) -> CustomGroup:
    """Thêm nhóm riêng. Tên trùng, từ khoá sai → `ValueError` nói rõ chỗ sai."""
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Hãy đặt tên cho nhóm.")
    if len(clean_name) > MAX_NAME:
        raise ValueError(f"Tên nhóm tối đa {MAX_NAME} ký tự.")
    base = load_taxonomy()
    taken = [c.name for axis in AXES for c in base.of(axis)]
    taken += list(CustomGroup.objects.values_list("name", flat=True))
    if any(other.casefold() == clean_name.casefold() for other in taken):
        raise ValueError(f"Tên «{clean_name}» trùng một nhóm đã có — chọn tên khác.")
    strong_words, weak_words = check_keywords(strong, weak)
    with transaction.atomic():
        group = CustomGroup.objects.create(
            code=f"tam-{timezone.now().timestamp()}",
            name=clean_name,
            strong=list(strong_words),
            weak=list(weak_words),
        )
        # Khoá chính SQLite AUTOINCREMENT không dùng lại số đã xoá → mã không bao giờ trùng nhóm cũ.
        group.code = f"u_{group.pk}"
        group.save(update_fields=["code"])
    return group


def delete_custom_group(code: str) -> None:
    """Xoá nhóm riêng và mọi nhãn của nó trong cùng một transaction (không để nhãn mồ côi)."""
    with transaction.atomic():
        RepoLabel.objects.filter(code=code, custom=True).delete()
        deleted, _ = CustomGroup.objects.filter(code=code).delete()
    if not deleted:
        raise ValueError("Không có nhóm riêng này (có thể đã bị xoá).")


def check_keywords(
    strong: Sequence[str], weak: Sequence[str]
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Kiểm từ khoá: chữ thường, ≤ 40 ký tự, không trùng; cần 1 từ mạnh hoặc 2 từ yếu."""
    checked: list[tuple[str, ...]] = []
    seen: set[str] = set()
    for words in (strong, weak):
        clean: list[str] = []
        for word in words:
            value = word.strip()
            if not value:
                continue
            if len(value) > MAX_WORD:
                raise ValueError(f"Từ khoá «{value[:20]}…» dài quá {MAX_WORD} ký tự.")
            if value != value.lower():
                raise ValueError(f"Từ khoá «{value}» phải viết chữ thường.")
            if value in seen:
                raise ValueError(f"Từ khoá «{value}» bị lặp.")
            seen.add(value)
            clean.append(value)
        if len(clean) > MAX_WORDS:
            raise ValueError(f"Mỗi loại từ khoá tối đa {MAX_WORDS} từ.")
        checked.append(tuple(clean))
    strong_words, weak_words = checked
    if not strong_words and len(weak_words) < 2:
        raise ValueError("Cần ít nhất một từ khoá mạnh, hoặc hai từ khoá yếu.")
    return strong_words, weak_words


def signature() -> str:
    """Dấu băm của bộ nhóm riêng hiện tại (mã, tên, từ khoá)."""
    rows = list(CustomGroup.objects.order_by("pk").values_list("code", "name", "strong", "weak"))
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()


def custom_labels_pending() -> bool:
    """Bộ nhóm riêng đã đổi mà việc nền chưa gắn lại nhãn."""
    state = CustomLabelState.objects.first()
    if state is None:
        return CustomGroup.objects.exists()
    return state.signature != signature()


def apply_custom_labels(*, force: bool = False) -> CustomOutcome | None:
    """Gắn / gỡ nhãn nhóm riêng cho cả kho. Bộ nhóm riêng không đổi và không `force` → `None`.

    Rẻ khi không có gì đổi (hai câu truy vấn), nên đặt được trong việc định kỳ 5 phút. Lượt hằng
    ngày gọi `force=True` để repo mới vào kho cũng được gắn.
    """
    current = signature()
    state = CustomLabelState.objects.first()
    if not force and state is not None and state.signature == current:
        return None
    if not force and state is None and not CustomGroup.objects.exists():
        return None
    groups = [
        (group.code, group.name, GroupKeywords(strong=tuple(group.strong), weak=tuple(group.weak)))
        for group in CustomGroup.objects.all()
    ]
    wanted: dict[tuple[int, str], str] = {}
    if groups:
        repos = Repository.objects.only("pk", "github_id", "full_name", "description", "topics")
        for repo in repos.order_by("pk").iterator(chunk_size=2000):
            prompt = _for_prompt(repo)
            for code, name, keywords in groups:
                points, matched = match_group(keywords, prompt)
                if points >= ASPECT_MIN_POINTS:
                    wanted[(repo.pk, code)] = _note(name, matched)
    existing = {
        (repository_id, code): (pk, note)
        for pk, repository_id, code, note in RepoLabel.objects.filter(custom=True).values_list(
            "pk", "repository_id", "code", "note"
        )
    }
    removed = [pk for key, (pk, _note_) in existing.items() if key not in wanted]
    added = [key for key in wanted if key not in existing]
    renamed = [
        (pk, wanted[key])
        for key, (pk, note) in existing.items()
        if key in wanted and note != wanted[key]
    ]
    for start in range(0, max(len(removed), len(added), len(renamed)), _BATCH):
        with transaction.atomic():
            RepoLabel.objects.filter(pk__in=removed[start : start + _BATCH]).delete()
            RepoLabel.objects.bulk_create(
                [
                    RepoLabel(
                        repository_id=repository_id,
                        axis=RepoLabel.Axis.ASPECTS,
                        code=code,
                        custom=True,
                        note=wanted[(repository_id, code)],
                    )
                    for repository_id, code in added[start : start + _BATCH]
                ]
            )
            for pk, note in renamed[start : start + _BATCH]:
                RepoLabel.objects.filter(pk=pk).update(note=note)
    CustomLabelState.objects.update_or_create(
        pk=1, defaults={"signature": current, "applied_at": timezone.now()}
    )
    return CustomOutcome(labelled=len(added), removed=len(removed))


def preview_custom_group(
    *, strong: Sequence[str], weak: Sequence[str], examples: int = 10
) -> Preview:
    """Bộ từ khoá này sẽ gắn nhóm cho bao nhiêu repo trong kho (đúng hàm gắn thật), kèm ví dụ."""
    strong_words, weak_words = check_keywords(strong, weak)
    keywords = GroupKeywords(strong=strong_words, weak=weak_words)
    count = 0
    found: list[PreviewRepo] = []
    repos = Repository.objects.only(
        "pk", "github_id", "full_name", "description", "topics", "stars"
    )
    for repo in repos.order_by("-stars", "pk").iterator(chunk_size=2000):
        points, matched = match_group(keywords, _for_prompt(repo))
        if points >= ASPECT_MIN_POINTS:
            count += 1
            if len(found) < examples:
                found.append(PreviewRepo(repo.full_name, repo.stars, matched))
    return Preview(count=count, examples=tuple(found))


def _for_prompt(repo: Repository) -> RepoForPrompt:
    return RepoForPrompt(
        id=repo.github_id,
        full_name=repo.full_name,
        description=repo.description,
        topics=tuple(str(topic) for topic in repo.topics),
        language="",
    )


def _note(name: str, keywords: tuple[str, ...]) -> str:
    note = f"Nhóm riêng «{name}»: {', '.join(keywords)}"
    return note if len(note) <= 200 else note[:199] + "…"
