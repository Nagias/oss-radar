"""Form bật / tắt một nhóm (POST từ trang Mục quan tâm)."""

from django import forms

from features.taxonomy.categories import AXES


class GroupSwitchForm(forms.Form):
    axis = forms.ChoiceField(label="Lớp", choices=[(axis, axis) for axis in AXES])
    code = forms.CharField(label="Mã nhóm", max_length=40)
    enabled = forms.ChoiceField(label="Trạng thái", choices=[("on", "Bật"), ("off", "Tắt")])
