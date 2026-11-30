"""Form của trang Mục quan tâm (POST): bật / tắt một nhóm, tăng mức quét của một nhóm."""

from django import forms

from features.taxonomy.categories import AXES


class GroupForm(forms.Form):
    axis = forms.ChoiceField(label="Lớp", choices=[(axis, axis) for axis in AXES])
    code = forms.CharField(label="Mã nhóm", max_length=40)


class GroupSwitchForm(GroupForm):
    enabled = forms.ChoiceField(label="Trạng thái", choices=[("on", "Bật"), ("off", "Tắt")])
