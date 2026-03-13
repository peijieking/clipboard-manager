import sys
sys.path.insert(0, '.')
import clipboard_gui
import re

# Reset globals
clipboard_gui.history_with_time = []
clipboard_gui.history = {}

# Load test data
clipboard_gui.load_history_from_file()
print(f'History loaded: {len(clipboard_gui.history_with_time)} items')

# Test keyword search
print("\n=== Test 1: Keyword search 'Hello' ===")
filter_text = "Hello"
for original_idx, item in enumerate(clipboard_gui.history_with_time):
    content = item['full_content']
    if filter_text.lower() in content.lower():
        print(f"Match: [{item['time']}] {item['content']}")

# Test regex search
print("\n=== Test 2: Regex search '测试.*内容' ===")
filter_text = "测试.*内容"
for original_idx, item in enumerate(clipboard_gui.history_with_time):
    content = item['full_content']
    try:
        if re.search(filter_text, content, re.IGNORECASE):
            print(f"Match: [{item['time']}] {item['content']}")
    except re.error as e:
        print(f"Regex error: {e}")

# Test Chinese search
print("\n=== Test 3: Chinese search '第二条' ===")
filter_text = "第二条"
for original_idx, item in enumerate(clipboard_gui.history_with_time):
    content = item['full_content']
    if filter_text in content:
        print(f"Match: [{item['time']}] {item['content']}")

print("\n=== Search tests completed! ===")
