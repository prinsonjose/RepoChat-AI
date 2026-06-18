import zipfile
import os


def extract_zip(zip_path: str, extract_to: str) -> str:
    """
    Extract a ZIP archive to the target directory.
    Raises ValueError for invalid or corrupt ZIP files.
    """
    if not os.path.exists(zip_path):
        raise ValueError(f"ZIP file not found: {zip_path}")

    if not zipfile.is_zipfile(zip_path):
        raise ValueError(
            "The uploaded file is not a valid ZIP archive. "
            "Please upload a proper .zip file."
        )

    os.makedirs(extract_to, exist_ok=True)

    try:
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(extract_to)
    except zipfile.BadZipFile:
        raise ValueError("The ZIP file is corrupted or incomplete.")
    except Exception as e:
        raise ValueError(f"Failed to extract ZIP file: {e}")

    return extract_to