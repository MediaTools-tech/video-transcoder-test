import shutil
import subprocess


def binary_status(binary: str) -> tuple[bool, str | None]:
    """Return whether a binary is executable and its first version line."""
    resolved = shutil.which(binary)
    if not resolved:
        return False, None
    try:
        result = subprocess.run(
            [resolved, "-version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, None
    if result.returncode != 0:
        return False, None
    output = (result.stdout or result.stderr).splitlines()
    return True, output[0].strip() if output else None
