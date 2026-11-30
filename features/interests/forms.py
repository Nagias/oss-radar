"""Form của trang Mục quan tâm (POST): bật / tắt một nhóm, tăng mức quét của một nhóm."""

from django import forms

from features.taxonomy.categories import AXES


class GroupForm(forms.Form):
    axis = forms.ChoiceField(label="Lớp", choices=[(axis, axis) for axis in AXES])
    code = forms.CharField(label="Mã nhóm", max_length=40)


class CustomGroupForm(forms.Form):
    """Thêm nhóm riêng (F-016 gói C). Từ khoá cách nhau bằng dấu phẩy hoặc xuống dòng."""

    name = forms.CharField(label="Tên nhóm", max_length=60)
    strong = forms.CharField(
        label="Từ khoá mạnh",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Một từ là đủ xếp vào nhóm, ví dụ: 淘宝, shopify, dropshipping.",
    )
    weak = forms.CharField(
        label="Từ khoá yếu",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Phải có hai từ yếu cùng khớp mới tính, ví dụ: shop, store, cart.",
    )
    action = forms.ChoiceField(choices=[("preview", "Xem trước"), ("save", "Lưu nhóm")])

    def words(self, field: str) -> list[str]:
        raw: str = self.cleaned_data.get(field) or ""
        parts = raw.replace("\n", ",").split(",")
        return [word.strip().lower() for word in parts if word.strip()]


class GroupSwitchForm(GroupForm):
    enabled = forms.ChoiceField(label="Trạng thái", choices=[("on", "Bật"), ("off", "Tắt")])
