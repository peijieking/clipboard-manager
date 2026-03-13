import sys
sys.path.insert(0, '.')
import os
print("Current dir:", os.getcwd())
print("File exists:", os.path.exists("clipboard_history.md"))

from clipboard_gui import load_history_from_file, history_with_time, get_first_line, ENTRY_SEPARATOR

print("ENTRY_SEPARATOR:", repr(ENTRY_SEPARATOR))
load_history_from_file()
print("Loaded items count:", len(history_with_time))
print("Loaded items:")
for i, item in enumerate(history_with_time):
    print(f'{i}: content="{item["content"]}"')
    print(f'   full_content first 50 chars: "{repr(item["full_content"][:50])}"')
    print(f'   get_first_line test: "{get_first_line(item["full_content"])}"')
    print()
