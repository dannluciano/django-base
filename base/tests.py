from io import BytesIO
from tempfile import TemporaryDirectory

from base.forms import FlatPageForm
from django.contrib.auth import get_user_model
from django.contrib.flatpages.models import FlatPage
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image


class FlatPageProseEditorTests(TestCase):
    def test_editor_keeps_saved_content_and_enables_image_picker(self):
        form = FlatPageForm(instance=FlatPage(content="<p>Conteúdo salvo</p>"))

        self.assertEqual(form["content"].value(), "<p>Conteúdo salvo</p>")
        extensions = form.fields["content"].widget.get_config()["extensions"]
        self.assertTrue(extensions["Image"])
        self.assertTrue(extensions["Caption"])
        self.assertEqual(
            extensions["Figure"]["pickerUrl"],
            reverse("prose_editor_image_picker"),
        )


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class ProseEditorImagePickerTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        self.addCleanup(self.media_directory.cleanup)

        user = get_user_model().objects.create_user(
            username="editor",
            password="test-password",
            is_staff=True,
        )
        self.client.force_login(user)
        self.url = reverse("prose_editor_image_picker")

    @staticmethod
    def make_png_upload():
        image = Image.new("RGB", (2, 2), color="red")
        content = BytesIO()
        image.save(content, format="PNG")
        return SimpleUploadedFile(
            "test.png", content.getvalue(), content_type="image/png"
        )

    def test_picker_requires_staff_login(self):
        self.client.logout()

        response = self.client.get(self.url, {"CKEditorFuncNum": "-4"})

        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_picker_accepts_negative_callback_and_stores_uploaded_image(self):
        response = self.client.post(
            f"{self.url}?CKEditorFuncNum=-4",
            {"image": self.make_png_upload()},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "callFunction")
        self.assertContains(response, 'id="callback-num" type="application/json">-4')
        self.assertContains(response, "prose-editor/")

        directories, filenames = default_storage.listdir("prose-editor")
        self.assertEqual(directories, [])
        self.assertEqual(len(filenames), 1)
        self.assertTrue(default_storage.exists(f"prose-editor/{filenames[0]}"))

    def test_picker_rejects_invalid_image_data(self):
        response = self.client.post(
            f"{self.url}?CKEditorFuncNum=-4",
            {
                "image": SimpleUploadedFile(
                    "not-an-image.png", b"not an image", content_type="image/png"
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors["image"])
        directories, filenames = default_storage.listdir("")
        self.assertEqual(directories, [])
        self.assertEqual(filenames, [])

    def test_picker_rejects_malformed_callback_number(self):
        response = self.client.get(self.url, {"CKEditorFuncNum": "--4"})

        self.assertEqual(response.status_code, 400)
