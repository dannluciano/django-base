import uuid

from django import forms
from django.contrib import admin
from django.core.files.storage import default_storage
from django.shortcuts import render
from django.views.decorators.http import require_http_methods


class ImageUploadForm(forms.Form):
    image = forms.ImageField(label="Imagem")

    def clean_image(self):
        image = self.cleaned_data["image"]
        if image.size > 10 * 1024 * 1024:
            raise forms.ValidationError("A imagem deve ter no máximo 10 MB.")

        image_format = getattr(image.image, "format", "").upper()
        extensions = {
            "JPEG": "jpg",
            "PNG": "png",
            "GIF": "gif",
            "WEBP": "webp",
        }
        if image_format not in extensions:
            raise forms.ValidationError(
                "Envie uma imagem JPEG, PNG, GIF ou WebP."
            )
        return image


@require_http_methods(["GET", "POST"])
def prose_editor_image_picker(request):
    callback_num = request.GET.get("CKEditorFuncNum", "")
    is_valid_callback_num = callback_num.isdecimal() or (
        callback_num.startswith("-") and callback_num[1:].isdecimal()
    )
    if not is_valid_callback_num or len(callback_num) > 10:
        return render(
            request,
            "admin/prose_editor/image_picker.html",
            {"error": "Parâmetro CKEditorFuncNum inválido."},
            status=400,
        )

    form = ImageUploadForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
    )
    image_url = None
    if request.method == "POST" and form.is_valid():
        image = form.cleaned_data["image"]
        image_format = image.image.format.upper()
        extension = {
            "JPEG": "jpg",
            "PNG": "png",
            "GIF": "gif",
            "WEBP": "webp",
        }[image_format]
        name = f"prose-editor/{uuid.uuid4().hex}.{extension}"
        stored_name = default_storage.save(name, image)
        image_url = default_storage.url(stored_name)

    return render(
        request,
        "admin/prose_editor/image_picker.html",
        {
            "form": form,
            "callback_num": int(callback_num),
            "image_url": image_url,
        },
    )


prose_editor_image_picker = admin.site.admin_view(prose_editor_image_picker)
