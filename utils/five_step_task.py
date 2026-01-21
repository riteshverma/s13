"""
Five-step computer task using SimpleWindowAPI.
Each step is logged explicitly.
"""
from __future__ import annotations

from gui_controller import SimpleWindowAPI


def run_five_step_task() -> None:
    api = SimpleWindowAPI()

    print("Step 1: Get computer name")
    computer = api.get_computer_name()
    print(f"Computer name: {computer}")

    print("Step 2: Get user name")
    user = api.get_user_name()
    print(f"User name: {user}")

    print("Step 3: Get cursor position")
    cursor_pos = api.get_cursor_position()
    print(f"Cursor position: {cursor_pos}")

    print("Step 4: Count visible windows")
    windows = api.get_windows()
    window_count = len(windows)
    print(f"Visible windows: {window_count}")

    print("Step 5: Show summary message box")
    summary = f"Computer: {computer} | User: {user} | Cursor: {cursor_pos} | Windows: {window_count}"
    api.show_message("Five Step Task", summary)


if __name__ == "__main__":
    run_five_step_task()
