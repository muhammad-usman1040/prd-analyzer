import pytest
from fastapi import HTTPException

from app.main import validate_upload


@pytest.mark.parametrize("filename", ["brief.pdf", "brief.docx", "photo.jpg", "photo.jpeg", "photo.png"])
def test_accepts_allowed_file_types(filename):
    assert validate_upload(filename, 12) == "." + filename.rsplit(".", 1)[1]


def test_rejects_unsupported_file_with_formats_and_limit():
    with pytest.raises(HTTPException) as error:
        validate_upload("brief.txt", 12)
    assert error.value.status_code == 400
    assert "PDF, DOCX, JPG/JPEG, PNG" in error.value.detail
    assert "5 MB" in error.value.detail


def test_rejects_file_over_five_megabytes():
    with pytest.raises(HTTPException) as error:
        validate_upload("brief.pdf", 5 * 1024 * 1024 + 1)
    assert error.value.status_code == 413
    assert "5 MB" in error.value.detail


def test_accepts_exact_five_megabyte_limit():
    assert validate_upload("brief.pdf", 5 * 1024 * 1024) == ".pdf"


def test_rejects_empty_file():
    with pytest.raises(HTTPException) as error:
        validate_upload("brief.pdf", 0)
    assert error.value.status_code == 400
