"""Trang Mục quan tâm — lớp mỏng: nhận form → gọi services → hiển thị."""

from typing import Any

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from features.interests import services
from features.interests.forms import CustomGroupForm, GroupForm, GroupSwitchForm
from features.rising import services as rising
from features.taxonomy import services as taxonomy

_BAD_REQUEST = "Yêu cầu không hợp lệ — tải lại trang rồi bấm lại."


@require_http_methods(["GET", "POST"])
def interests_page(request: HttpRequest) -> HttpResponse:
    error = ""
    if request.method == "POST":
        form = GroupSwitchForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                services.set_enabled(data["axis"], data["code"], enabled=data["enabled"] == "on")
            except ValueError as exc:
                error = str(exc)
            else:
                return redirect("interests:page")
        else:
            error = _BAD_REQUEST
    return _render(request, error)


@require_POST
def raise_budget(request: HttpRequest) -> HttpResponse:
    """Nâng mức quét của mọi truy vấn theo dõi thuộc một nhóm lên bậc kế tiếp (F-016 gói B)."""
    form = GroupForm(request.POST)
    if not form.is_valid():
        return _render(request, _BAD_REQUEST)
    try:
        rising.raise_group_budget(form.cleaned_data["axis"], form.cleaned_data["code"])
    except ValueError as exc:
        return _render(request, str(exc))
    return redirect("interests:page")


@require_POST
def custom_group(request: HttpRequest) -> HttpResponse:
    """Thêm nhóm riêng: "Xem trước" chỉ đếm (không lưu); "Lưu nhóm" lưu, việc nền gắn nhãn sau."""
    form = CustomGroupForm(request.POST)
    if not form.is_valid():
        return _render(request, "Hãy nhập tên nhóm (tối đa 60 ký tự).", custom_form=form)
    strong, weak = form.words("strong"), form.words("weak")
    try:
        if form.cleaned_data["action"] == "preview":
            preview = taxonomy.preview_custom_group(strong=strong, weak=weak)
            return _render(request, "", custom_form=form, preview=preview)
        taxonomy.add_custom_group(form.cleaned_data["name"], strong=strong, weak=weak)
    except ValueError as exc:
        return _render(request, str(exc), custom_form=form)
    return redirect("interests:page")


@require_POST
def custom_group_delete(request: HttpRequest, code: str) -> HttpResponse:
    try:
        services.delete_custom_group(code)
    except ValueError as exc:
        return _render(request, str(exc))
    return redirect("interests:page")


def _render(
    request: HttpRequest,
    error: str,
    *,
    custom_form: CustomGroupForm | None = None,
    preview: taxonomy.Preview | None = None,
) -> HttpResponse:
    rows = services.group_rows()
    watches = rising.group_watch_summary()
    items = [(row, watches.get((row.axis, row.category.code))) for row in rows]
    context: dict[str, Any] = {
        "audience": [item for item in items if item[0].axis == "audience"],
        "aspects": [item for item in items if item[0].axis == "aspects"],
        "max_estimate": rising.daily_max_estimate(),
        "custom_form": custom_form or CustomGroupForm(),
        "preview": preview,
        "custom_pending": taxonomy.custom_labels_pending(),
        "error": error,
    }
    return render(request, "interests/page.html", context, status=400 if error else 200)
