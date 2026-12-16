# forms.py
from typing import ClassVar

from django import forms
from django.contrib.flatpages.models import FlatPage
from django.urls import reverse_lazy
from django_prose_editor.widgets import AdminProseEditorWidget


class FlatPageForm(forms.ModelForm):
    class Meta:
        model = FlatPage
        fields = (
            "url",
            "title",
            "enable_comments",
            "registration_required",
            "template_name",
            "content",
            "sites",
        )
        widgets: ClassVar[dict[str, forms.Widget]] = {
            "content": AdminProseEditorWidget(
                config={
                    "extensions": {
                        "Bold": True,
                        "Italic": True,
                        "Strike": True,
                        "Underline": True,
                        "HardBreak": True,
                        # Structure
                        "Heading": {
                            "levels": [1, 2, 3]  # Only allow h1, h2, h3
                        },
                        "BulletList": True,
                        "OrderedList": True,
                        "ListItem": True,  # Used by BulletList and OrderedList
                        "Blockquote": True,
                        # Advanced extensions
                        "Link": {
                            "enableTarget": True,  # Enable "open in new window"
                            "protocols": ["http", "https", "mailto"],  # Limit protocols
                        },
                        "Table": True,
                        "TableRow": True,
                        "TableHeader": True,
                        "TableCell": True,
                        # Editor capabilities
                        "History": True,  # Enables undo/redo
                        "HTML": True,  # Allows HTML view
                        "SpecialCharacters": True,  # Shows nbsp and soft hyphens
                        "Image": True,
                        "Caption": True,
                        "Figure": {
                            "pickerUrl": reverse_lazy("prose_editor_image_picker"),
                        },
                    },
                },
                preset="configurable",
            ),
        }
