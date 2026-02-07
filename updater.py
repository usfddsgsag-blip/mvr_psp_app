from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time

# Windows message box for user-visible errors (works even if built with --noconsole)
def _msgbox(title: str, text: str) -> None:
    if sys.platform.startswith("win"):
        try:
            import ctypes  # noqa
            ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)  # MB_ICONERROR
            return
        except Exception:
            pass
    # fallback
    print(f"[{title}] {text}", file=sys.stderr)


def wait_for_pid(pid: int, timeout_sec: int = 180) -> None:
    """Wait for the main app process to exit (Windows)."""
    if not sys.platform.startswith("win"):
        time.sleep(1.0)
        return

    try:
        import ctypes  # noqa

        SYNCHRONIZE = 0x00100000
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(
            SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION,
            False,
            int(pid),
        )
        if not handle:
            return
        try:
            ms = int(timeout_sec * 1000)
            ctypes.windll.kernel32.WaitForSingleObject(handle, ms)
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    except Exception:
        # Worst case: just sleep a bit.
        time.sleep(2.0)


def replace_file(new_file: str, target_file: str) -> None:
    """Replace target_file with new_file, keeping a .bak."""
    target_file = os.path.abspath(target_file)
    new_file = os.path.abspath(new_file)
    bak = target_file + ".bak"

    # Ensure target dir exists
    os.makedirs(os.path.dirname(target_file), exist_ok=True)

    # Clean old bak
    if os.path.exists(bak):
        try:
            os.remove(bak)
        except Exception:
            pass

    # Move current to .bak
    if os.path.exists(target_file):
        try:
            os.rename(target_file, bak)
        except Exception:
            # fallback: copy
            try:
                shutil.copy2(target_file, bak)
            except Exception:
                pass

    # Move new into place with retries (Windows can keep a lock for a moment)
    last_err: Exception | None = None
    for _ in range(20):
        try:
            shutil.move(new_file, target_file)
            return
        except Exception as e:
            last_err = e
            time.sleep(0.35)

    # If failed, try restore .bak
    try:
        if os.path.exists(bak) and not os.path.exists(target_file):
            os.rename(bak, target_file)
    except Exception:
        pass

    raise RuntimeError(f"Failed to replace exe: {last_err}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True, help="PID of the running main app")
    ap.add_argument("--target", type=str, required=True, help="Path to installed main exe")
    ap.add_argument("--new", dest="new_file", type=str, required=True, help="Path to downloaded new exe")
    args = ap.parse_args()

    try:
        wait_for_pid(args.pid, timeout_sec=240)
        replace_file(args.new_file, args.target)

        # Launch the updated app
        subprocess.Popen([os.path.abspath(args.target)], close_fds=True)
        return 0
    except Exception as e:
        _msgbox("Update failed", str(e))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
