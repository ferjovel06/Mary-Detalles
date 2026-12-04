"""Compatibility import used by migration 0001_initial; API code lives in views/."""
from commerce.validators.catalog import validate_photo_urls

__all__ = ["validate_photo_urls"]
