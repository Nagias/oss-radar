"""Trang Mục quan tâm — lớp mỏng: nhận form → gọi services → hiển thị."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from features.interests import services
from features.interests.forms import GroupSwitchForm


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
            error = "Yêu cầu bật / tắt không hợp lệ — tải lại trang rồi bấm lại."
    rows = services.group_rows()
    context = {
        "audience": [row for row in rows if row.axis == "audience"],
        "aspects": [row for row in rows if row.axis == "aspects"],
        "error": error,
    }
    return render(request, "interests/page.html", context, status=400 if error else 200)
