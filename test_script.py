import sys
sys.path.insert(0, '.')
import clipboard_gui

# Reset globals
clipboard_gui.history_with_time = []
clipboard_gui.history = {}

# Test loading history
clipboard_gui.load_history_from_file()
print(f'History loaded: {len(clipboard_gui.history_with_time)} items')
for i, item in enumerate(clipboard_gui.history_with_time):
    print(f'{i+1}. [{item["time"]}] {item["content"][:50]}...')

# Test saving history
print("\nTesting save...")
clipboard_gui.save_history_to_file()
print("Save completed!")

# Test reloading
clipboard_gui.history_with_time = []
clipboard_gui.history = {}
clipboard_gui.load_history_from_file()
print(f'\nAfter reload: {len(clipboard_gui.history_with_time)} items')
for i, item in enumerate(clipboard_gui.history_with_time):
    print(f'{i+1}. [{item["time"]}] {item["content"][:50]}...')
