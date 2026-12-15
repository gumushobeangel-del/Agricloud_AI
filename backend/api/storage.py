"""
Custom Cloudinary media storage backend for Django 5+.

Replaces django-cloudinary-storage which is incompatible with Django 5
because it references the removed STATICFILES_STORAGE setting.

Only handles MEDIA uploads (profile pictures, crop images).
Static files are served by WhiteNoise — Cloudinary is not involved.
"""
import os

import cloudinary
import cloudinary.uploader
import cloudinary.api
from django.conf import settings
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


def _configure_cloudinary():
    cfg = getattr(settings, "CLOUDINARY_STORAGE", {})
    cloudinary.config(
        cloud_name=cfg.get("CLOUD_NAME", ""),
        api_key=cfg.get("API_KEY", ""),
        api_secret=cfg.get("API_SECRET", ""),
        secure=True,
    )


@deconstructible
class CloudinaryMediaStorage(Storage):
    """
    Django 5-compatible storage backend that saves uploaded files to Cloudinary.
    Returns a full HTTPS URL as the file's URL.
    """

    def __init__(self):
        _configure_cloudinary()

    # ------------------------------------------------------------------ #
    # Required Storage interface                                           #
    # ------------------------------------------------------------------ #

    def _save(self, name, content):
        _configure_cloudinary()
        # Strip the extension — Cloudinary adds it back via format.
        public_id = os.path.splitext(name)[0]
        result = cloudinary.uploader.upload(
            content,
            public_id=public_id,
            overwrite=True,
            resource_type="auto",
        )
        # Return the public_id so Django stores a stable identifier.
        return result["public_id"]

    def _open(self, name, mode="rb"):
        # Cloudinary files are accessed via URL, not opened as local files.
        raise NotImplementedError("CloudinaryMediaStorage does not support opening files.")

    def exists(self, name):
        _configure_cloudinary()
        try:
            cloudinary.api.resource(name)
            return True
        except cloudinary.exceptions.NotFound:
            return False
        except Exception:
            return False

    def url(self, name):
        _configure_cloudinary()
        return cloudinary.CloudinaryImage(name).build_url(secure=True)

    def delete(self, name):
        _configure_cloudinary()
        try:
            cloudinary.uploader.destroy(name, resource_type="auto")
        except Exception:
            pass

    def size(self, name):
        _configure_cloudinary()
        try:
            resource = cloudinary.api.resource(name)
            return resource.get("bytes", 0)
        except Exception:
            return 0
