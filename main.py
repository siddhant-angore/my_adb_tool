"""ADB Screenshot & Video Recording Tool."""

import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

_scrcpy_proc = None

# ANSI colors
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"


# ── UI Helpers ───────────────────────────────────────────────


def print_banner():
    title = "ADB Screenshot & Video Tool"
    width = len(title) + 4
    print(f"\n{CYAN}{BOLD}╔{'═' * width}╗")
    print(f"║  {title}  ║")
    print(f"╚{'═' * width}╝{RESET}\n")


def print_menu():
    mirror_status = f" {GREEN}(running){RESET}" if is_mirror_running() else ""
    print(f"  {BOLD}[1]{RESET} Take Screenshot")
    print(f"  {BOLD}[2]{RESET} Record Video")
    print(f"  {BOLD}[3]{RESET} Start Screen Mirror{mirror_status}")
    print(f"  {BOLD}[4]{RESET} Stop Screen Mirror{mirror_status}")
    print(f"  {BOLD}[5]{RESET} Exit")
    print()


def print_success(msg):
    print(f"  {GREEN}{BOLD}✓{RESET} {msg}")


def print_error(msg):
    print(f"  {RED}{BOLD}✗{RESET} {msg}")


def print_info(msg):
    print(f"  {CYAN}ℹ{RESET} {msg}")


def get_choice(prompt="Select an option"):
    return input(f"  {YELLOW}{BOLD}{prompt}: {RESET}").strip()


# ── ADB Wrappers ─────────────────────────────────────────────


def run_adb(*args):
    return subprocess.run(
        ["adb", *args],
        capture_output=True,
        text=True,
        timeout=30,
    )


def check_tool_available(tool, install_hint):
    if not shutil.which(tool):
        print_error(f"{tool} not found in PATH. {install_hint}")
        return False
    return True


def check_scrcpy_available():
    return check_tool_available("scrcpy", "Install with: brew install scrcpy")


def check_adb_available():
    return check_tool_available("adb", "Install Android SDK platform-tools.")


def check_device_connected():
    result = run_adb("devices")
    lines = result.stdout.strip().splitlines()
    for line in lines[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            print_success(f"Device connected: {parts[0]}")
            return True
    print_error(
        "No Android device connected. Connect via USB and enable USB debugging."
    )
    return False


def preflight_checks():
    if not check_adb_available():
        sys.exit(1)
    if not check_device_connected():
        sys.exit(1)


# ── Mirror ───────────────────────────────────────────────────


def is_mirror_running():
    return _scrcpy_proc is not None and _scrcpy_proc.poll() is None


def start_mirror():
    global _scrcpy_proc
    if is_mirror_running():
        print_info("Mirror is already running.")
        return
    if not check_scrcpy_available():
        return
    _scrcpy_proc = subprocess.Popen(
        ["scrcpy", "--window-title", "ADB Mirror"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print_success("Screen mirror started. Use other options while mirroring.")


def stop_mirror():
    global _scrcpy_proc
    if not is_mirror_running():
        print_info("No mirror session running.")
        return
    _scrcpy_proc.terminate()
    try:
        _scrcpy_proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        _scrcpy_proc.kill()
    _scrcpy_proc = None
    print_success("Screen mirror stopped.")


# ── Actions ──────────────────────────────────────────────────


def take_screenshot():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"screenshot_{timestamp}.png"
    device_path = "/sdcard/screenshot_tmp.png"
    local_dir = PROJECT_ROOT / "assets" / "screenshots"
    local_dir.mkdir(parents=True, exist_ok=True)
    local_path = local_dir / filename

    print_info("Capturing screenshot...")

    result = run_adb("shell", "screencap", "-p", device_path)
    if result.returncode != 0:
        print_error(f"screencap failed: {result.stderr.strip()}")
        return

    result = run_adb("pull", device_path, str(local_path))
    if result.returncode != 0:
        print_error(f"adb pull failed: {result.stderr.strip()}")
        return

    run_adb("shell", "rm", device_path)
    print_success(f"Screenshot saved to {local_path.relative_to(PROJECT_ROOT)}")


def record_video():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"video_{timestamp}.mp4"
    device_path = "/sdcard/screenrecord_tmp.mp4"
    local_dir = PROJECT_ROOT / "assets" / "videos"
    local_dir.mkdir(parents=True, exist_ok=True)
    local_path = local_dir / filename

    print_info("Recording started. Press Enter to stop...")

    proc = subprocess.Popen(
        ["adb", "shell", "screenrecord", device_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    try:
        input()
    except KeyboardInterrupt:
        print()

    run_adb("shell", "pkill", "-INT", "screenrecord")
    proc.wait(timeout=10)

    print_info("Finalizing video...")
    time.sleep(2)

    result = run_adb("pull", device_path, str(local_path))
    if result.returncode != 0:
        print_error(f"adb pull failed: {result.stderr.strip()}")
        return

    run_adb("shell", "rm", device_path)
    print_success(f"Video saved to {local_path.relative_to(PROJECT_ROOT)}")


# ── Main ─────────────────────────────────────────────────────


def main():
    print_banner()
    preflight_checks()

    actions = {
        "1": take_screenshot,
        "2": record_video,
        "3": start_mirror,
        "4": stop_mirror,
    }

    try:
        while True:
            print_menu()
            choice = get_choice()
            if choice == "5":
                if is_mirror_running():
                    stop_mirror()
                print_info("Goodbye!")
                break
            action = actions.get(choice)
            if action:
                action()
                print()
            else:
                print_error("Invalid choice. Try again.\n")
    except KeyboardInterrupt:
        print()
        if is_mirror_running():
            stop_mirror()
        print_info("Interrupted. Goodbye!")


if __name__ == "__main__":
    main()
