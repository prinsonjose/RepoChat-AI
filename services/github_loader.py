from git import Repo, GitCommandError, InvalidGitRepositoryError
import shutil
import os


def clone_repository(url: str, target_path: str) -> str:
    """
    Clone a GitHub repository to the target path.
    Raises ValueError for invalid URLs or git failures.
    """
    if not url or not url.strip():
        raise ValueError("Repository URL cannot be empty.")

    url = url.strip()

    # Basic URL validation
    if not (url.startswith("https://") or url.startswith("git@")):
        raise ValueError(
            f"Invalid repository URL: '{url}'. "
            "Please use a full HTTPS URL (e.g. https://github.com/user/repo)."
        )

    # Remove existing cloned directory
    if os.path.exists(target_path):
        try:
            shutil.rmtree(target_path)
        except Exception as e:
            raise ValueError(f"Could not remove existing directory: {e}")

    try:
        Repo.clone_from(url, target_path, depth=1)
    except GitCommandError as e:
        raise ValueError(
            f"Git clone failed. Make sure the URL is correct and the repo is public. "
            f"Details: {e}"
        )
    except Exception as e:
        raise ValueError(f"Failed to clone repository: {e}")

    return target_path