"""Hồ sơ quan tâm dạng file: xuất, nhập, hồ sơ mẫu (F-016 gói D, thiết kế mục 2.7).

Hồ sơ (JSON, `version` 1):
- `disabled`: nhóm đang tắt, dạng "audience:developer" / "aspects:game" / "custom:<tên nhóm riêng>";
- `custom_groups`: nhóm riêng {name, strong, weak};
- `watch_queries`: truy vấn theo dõi {label, query, min_stars, max_stars, budget, enabled, groups}.

Nhóm riêng được nhắc theo TÊN (mã `u_<số>` khác nhau giữa các bản cài). File nhập là dữ liệu
không tin cậy: kiểm chặt từng mục trước khi xem trước. Áp dụng chỉ THÊM nhóm riêng / truy vấn
chưa có (không sửa, không xoá cái đang có); danh sách nhóm tắt được đặt đúng như hồ sơ.

Module riêng (không nằm trong `services.py`) vì cần gọi `rising.services`, mà `rising` lại gọi
`interests.services`: tách ra để không có vòng import.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.db import transaction

from features.discovery.services import forbidden_qualifier_hint
from features.interests import services
from features.interests.models import DisabledGroup
from features.rising import services as rising
from features.taxonomy import services as taxonomy
from features.taxonomy.categories import AXES, OTHER

VERSION = 1
MAX_BYTES = 200_000
MAX_ITEMS = 200
TEMPLATES_DIR = Path(__file__).with_name("profile_templates")
_TOP_KEYS = {"version", "disabled", "custom_groups", "watch_queries"}
_QUERY_KEYS = {"label", "query", "min_stars", "max_stars", "budget", "enabled", "groups"}
_GROUP_KEYS = {"name", "strong", "weak"}


@dataclass(frozen=True, slots=True)
class Template:
    key: str
    name: str
    summary: str


@dataclass(frozen=True, slots=True)
class CustomSpec:
    name: str
    strong: tuple[str, ...]
    weak: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Plan:
    """Hồ sơ đã kiểm, kèm những gì sẽ đổi nếu áp dụng (để xem trước)."""

    disabled: frozenset[str]  # "axis:code" của nhóm gốc, "custom:<tên>" của nhóm riêng
    new_custom_groups: tuple[CustomSpec, ...]
    new_queries: tuple[Any, ...]  # rising.WatchSpec, nhóm riêng còn ở dạng ("custom", tên)
    turn_off: tuple[str, ...]  # tên nhóm sẽ tắt
    turn_on: tuple[str, ...]  # tên nhóm sẽ bật lại
    extra_calls: int  # lượt gọi tối đa thêm mỗi ngày do truy vấn mới (đang bật)


# --- Xuất -----------------------------------------------------------------------------------------


def export_profile() -> dict[str, Any]:
    names = {group.code: group.name for group in taxonomy.custom_groups()}

    def token(axis: str, code: str) -> str:
        return f"custom:{names[code]}" if code in names else f"{axis}:{code}"

    return {
        "version": VERSION,
        "disabled": sorted(token(axis, code) for axis, code in services.profile().disabled),
        "custom_groups": [
            {"name": group.name, "strong": group.strong, "weak": group.weak}
            for group in taxonomy.custom_groups()
        ],
        "watch_queries": [
            {
                "label": spec.label,
                "query": spec.query,
                "min_stars": spec.min_stars,
                "max_stars": spec.max_stars,
                "budget": spec.budget,
                "enabled": spec.enabled,
                "groups": sorted(token(axis, code) for axis, code in spec.groups),
            }
            for spec in rising.watch_specs()
        ],
    }


# --- Nhập: kiểm và xem trước ----------------------------------------------------------------------


def parse_profile(text: str) -> Plan:
    """Kiểm chặt một hồ sơ (chuỗi JSON), tính những gì sẽ đổi; sai chỗ nào → `ValueError`."""
    if len(text.encode()) > MAX_BYTES:
        raise ValueError("File hồ sơ quá lớn (tối đa 200 KB).")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"File không phải JSON hợp lệ: {exc.msg} (dòng {exc.lineno}).") from exc
    if not isinstance(data, dict):
        raise ValueError("File hồ sơ phải là một đối tượng JSON.")
    unknown = set(data) - _TOP_KEYS
    if unknown:
        raise ValueError(f"Khoá lạ trong hồ sơ: {', '.join(sorted(unknown))}.")
    if data.get("version") != VERSION:
        raise ValueError(f"Hồ sơ phải có phiên bản {VERSION}, đang là {data.get('version')!r}.")

    customs = _parse_custom_groups(data.get("custom_groups", []))
    existing_names = {group.name.casefold() for group in taxonomy.custom_groups()}
    custom_names = existing_names | {spec.name.casefold() for spec in customs}
    disabled = frozenset(_parse_tokens(data.get("disabled", []), custom_names, where="disabled"))
    for token in disabled:
        if token == f"aspects:{OTHER}":
            raise ValueError('Không tắt được nhóm "Khác" (nhóm bắt buộc).')
    queries = _parse_queries(data.get("watch_queries", []), custom_names)

    have = rising.existing_queries()
    new_queries = tuple(spec for spec in queries if spec.query not in have)
    new_customs = tuple(spec for spec in customs if spec.name.casefold() not in existing_names)
    current = _current_tokens()
    return Plan(
        disabled=disabled,
        new_custom_groups=new_customs,
        new_queries=new_queries,
        turn_off=tuple(_name(token) for token in _ordered(disabled - current)),
        turn_on=tuple(_name(token) for token in _ordered(current - disabled)),
        extra_calls=sum(spec.budget for spec in new_queries if spec.enabled),
    )


def apply_profile(plan: Plan) -> None:
    """Áp dụng hồ sơ đã kiểm: thêm nhóm riêng và truy vấn mới, đặt lại danh sách nhóm tắt."""
    with transaction.atomic():
        for spec in plan.new_custom_groups:
            taxonomy.add_custom_group(spec.name, strong=spec.strong, weak=spec.weak)
        codes = {group.name.casefold(): group.code for group in taxonomy.custom_groups()}

        def resolve(token: str) -> tuple[str, str]:
            axis, value = token.split(":", 1)
            return ("aspects", codes[value.casefold()]) if axis == "custom" else (axis, value)

        rising.add_watch_queries(
            [
                rising.WatchSpec(
                    label=spec.label,
                    query=spec.query,
                    min_stars=spec.min_stars,
                    max_stars=spec.max_stars,
                    budget=spec.budget,
                    enabled=spec.enabled,
                    groups=tuple(resolve(f"{axis}:{code}") for axis, code in spec.groups),
                )
                for spec in plan.new_queries
            ]
        )
        DisabledGroup.objects.all().delete()
        for token in sorted(plan.disabled):
            axis, code = resolve(token)
            services.set_enabled(axis, code, enabled=False)


# --- Hồ sơ mẫu ------------------------------------------------------------------------------------


def templates() -> list[Template]:
    """Hồ sơ mẫu đóng gói sẵn trong `profile_templates/` (theo thứ tự tên file)."""
    found: list[Template] = []
    for path in sorted(TEMPLATES_DIR.glob("*.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        key = path.stem.split("_", 1)[1]
        found.append(Template(key=key, name=meta["_name"], summary=meta["_summary"]))
    return found


def template_text(key: str) -> str:
    """Nội dung hồ sơ của một mẫu (bỏ hai khoá mô tả `_name`, `_summary`)."""
    for path in TEMPLATES_DIR.glob(f"*_{key}.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        return json.dumps({k: v for k, v in data.items() if not k.startswith("_")})
    raise ValueError("Không có hồ sơ mẫu này.")


# --- Hàm phụ --------------------------------------------------------------------------------------


def _parse_custom_groups(raw: object) -> list[CustomSpec]:
    items = _list(raw, "custom_groups")
    specs: list[CustomSpec] = []
    base_names = {c.name.casefold() for axis in AXES for c in taxonomy.load_taxonomy().of(axis)}
    seen: set[str] = set()
    for index, item in enumerate(items, start=1):
        where = f"nhóm riêng thứ {index}"
        if not isinstance(item, dict) or set(item) - _GROUP_KEYS:
            raise ValueError(f"{where}: chỉ được có name, strong, weak.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 60:
            raise ValueError(f"{where}: tên phải là chữ, 1 đến 60 ký tự.")
        if name.strip().casefold() in base_names or name.strip().casefold() in seen:
            raise ValueError(f"{where}: tên «{name}» trùng một nhóm đã có.")
        strong = _words(item.get("strong", []), where)
        weak = _words(item.get("weak", []), where)
        try:
            checked_strong, checked_weak = taxonomy.check_keywords(strong, weak)
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from exc
        seen.add(name.strip().casefold())
        specs.append(CustomSpec(name.strip(), checked_strong, checked_weak))
    return specs


def _parse_queries(raw: object, custom_names: set[str]) -> list[Any]:
    items = _list(raw, "watch_queries")
    specs: list[Any] = []
    for index, item in enumerate(items, start=1):
        where = f"truy vấn thứ {index}"
        if not isinstance(item, dict) or set(item) - _QUERY_KEYS:
            raise ValueError(f"{where}: khoá lạ (chỉ có {', '.join(sorted(_QUERY_KEYS))}).")
        label, query = item.get("label"), item.get("query")
        if not isinstance(label, str) or not label.strip() or len(label) > 60:
            raise ValueError(f"{where}: nhãn mảng phải là chữ, 1 đến 60 ký tự.")
        if not isinstance(query, str) or not query.strip() or len(query) > 256:
            raise ValueError(f"{where}: truy vấn phải là chữ, 1 đến 256 ký tự.")
        hint = forbidden_qualifier_hint(query)
        if hint is not None:
            raise ValueError(f"{where}: {hint}")
        min_stars, max_stars = item.get("min_stars", 10), item.get("max_stars")
        if not _count(min_stars) or not (max_stars is None or _count(max_stars)):
            raise ValueError(f"{where}: star tối thiểu / tối đa phải là số nguyên không âm.")
        budget = item.get("budget", 300)
        if budget not in rising.LADDER:
            raise ValueError(f"{where}: Mức quét phải là một trong {list(rising.LADDER)}.")
        enabled = item.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"{where}: enabled phải là true / false.")
        tokens = _parse_tokens(item.get("groups", []), custom_names, where=where)
        specs.append(
            rising.WatchSpec(
                label=label.strip(),
                query=query.strip(),
                min_stars=min_stars,
                max_stars=max_stars,
                budget=budget,
                enabled=enabled,
                groups=tuple(_pair(token) for token in sorted(tokens)),
            )
        )
    return specs


def _parse_tokens(raw: object, custom_names: set[str], *, where: str) -> list[str]:
    base = taxonomy.load_taxonomy()
    tokens: list[str] = []
    for value in _list(raw, where):
        if not isinstance(value, str) or ":" not in value:
            raise ValueError(f"{where}: nhóm «{value}» phải có dạng lớp:mã hoặc custom:tên.")
        axis, code = value.split(":", 1)
        if axis == "custom":
            if code.casefold() not in custom_names:
                raise ValueError(f"{where}: nhóm riêng «{code}» không có trong hồ sơ hay bản cài.")
        elif axis not in AXES or code not in base.codes(axis):  # type: ignore[arg-type]
            raise ValueError(f"{where}: nhóm «{value}» không có trong bộ nhóm.")
        tokens.append(value)
    return tokens


def _pair(token: str) -> tuple[str, str]:
    axis, code = token.split(":", 1)
    return axis, code


def _current_tokens() -> frozenset[str]:
    names = {group.code: group.name for group in taxonomy.custom_groups()}
    return frozenset(
        f"custom:{names[code]}" if code in names else f"{axis}:{code}"
        for axis, code in services.profile().disabled
    )


def _ordered(tokens: frozenset[str]) -> list[str]:
    """Theo thứ tự bộ nhóm (Dành cho ai trước, rồi Làm được gì, rồi nhóm riêng)."""
    order = [f"{axis}:{c.code}" for axis in AXES for c in taxonomy.load_taxonomy().of(axis)]
    return sorted(tokens, key=lambda t: (order.index(t) if t in order else len(order), t))


def _name(token: str) -> str:
    axis, code = token.split(":", 1)
    return code if axis == "custom" else taxonomy.load_taxonomy().name_of(code) or code


def _list(raw: object, where: str) -> list[Any]:
    if not isinstance(raw, list):
        raise ValueError(f"{where}: phải là danh sách.")
    if len(raw) > MAX_ITEMS:
        raise ValueError(f"{where}: tối đa {MAX_ITEMS} mục.")
    return raw


def _words(raw: object, where: str) -> list[str]:
    values = _list(raw, where)
    if not all(isinstance(value, str) for value in values):
        raise ValueError(f"{where}: từ khoá phải là chữ.")
    return [str(value) for value in values]


def _count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0
