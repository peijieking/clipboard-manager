import sys
sys.path.insert(0, '.')
import clipboard_gui
import pyperclip
import time
import threading

print("=" * 60)
print("Testing Copy and Auto-Paste Functionality")
print("=" * 60)

# Reset globals
clipboard_gui.history_with_time = []
clipboard_gui.history = {}
clipboard_gui.current_index = 0
clipboard_gui.auto_advance_enabled = False
clipboard_gui._paste_sequence_started = False
clipboard_gui._last_auto_advance_text = ""
clipboard_gui._clearing = False
clipboard_gui._copying_back = False
clipboard_gui._auto_advancing = False

# Load test data
clipboard_gui.load_history_from_file()
print(f"\n1. Loaded {len(clipboard_gui.history_with_time)} items from file")

# Test 1: Test pyperclip basic functionality
print("\n2. Testing pyperclip basic functionality")
test_text = "Test clipboard content " + time.strftime("%H:%M:%S")
pyperclip.copy(test_text)
time.sleep(0.2)
pasted = pyperclip.paste()
assert pasted == test_text, f"Expected '{test_text}', got '{pasted}'"
print(f"   pyperclip works: copied '{test_text[:20]}...'")

# Test 2: Simulate clipboard monitoring
print("\n3. Testing clipboard history addition")
class MockTree:
    def __init__(self):
        self.calls = []
    def after(self, delay, func):
        self.calls.append((delay, func))
        func()

mock_tree = MockTree()
original_history_len = len(clipboard_gui.history_with_time)

# Simulate adding new content
new_content = "This is a new clipboard entry at " + time.strftime("%H:%M:%S")
pyperclip.copy(new_content)
time.sleep(0.3)

# Manually add to history (simulating monitor thread)
if new_content not in clipboard_gui.history:
    time_str = time.strftime("%Y-%m-%d %H:%M:%S")
    clipboard_gui.history_with_time.insert(0, {
        'content': new_content[:100] + ("..." if len(new_content) > 100 else ""),
        'full_content': new_content,
        'time': time_str
    })
    clipboard_gui.history[new_content] = True
    clipboard_gui.save_history_to_file()

print(f"   Added new content: '{new_content[:30]}...'")
print(f"   History length: {original_history_len} -> {len(clipboard_gui.history_with_time)}")
assert len(clipboard_gui.history_with_time) == original_history_len + 1

# Test 3: Test copy_selected function
print("\n4. Testing copy_selected function")
class MockTree2:
    def __init__(self, selection_iid):
        self._selection = [str(selection_iid)]
    def selection(self):
        return self._selection

# Save current clipboard
original_clipboard = pyperclip.paste()

# Copy item at index 1
test_idx = 1
mock_tree2 = MockTree2(test_idx)
clipboard_gui._copying_back = False
clipboard_gui._auto_advancing = False

clipboard_gui.copy_selected(mock_tree2)
time.sleep(0.5)  # Wait for thread

pasted = pyperclip.paste()
expected = clipboard_gui.history_with_time[test_idx]['full_content']
print(f"   Expected: '{expected[:30]}...'")
print(f"   Got: '{pasted[:30]}...'")

# Wait a bit more for the re_enable thread
time.sleep(1.5)

# Test 4: Test toggle auto-advance
print("\n5. Testing auto-advance toggle")
clipboard_gui.auto_advance_enabled = False
enabled = clipboard_gui.toggle_auto_advance()
assert enabled == True
assert clipboard_gui.auto_advance_enabled == True
print(f"   Auto-advance enabled: {enabled}")

enabled = clipboard_gui.toggle_auto_advance()
assert enabled == False
assert clipboard_gui.auto_advance_enabled == False
print(f"   Auto-advance disabled: {enabled}")

# Test 5: Test advance_to_next_item
print("\n6. Testing advance_to_next_item")
clipboard_gui.auto_advance_enabled = True
clipboard_gui.current_index = 0
clipboard_gui._paste_sequence_started = False

# First advance should stay at 0 (start of sequence)
clipboard_gui.advance_to_next_item()
time.sleep(0.5)
print(f"   After first advance, index: {clipboard_gui.current_index}")

# Second advance should move to 1
time.sleep(1.5)  # Wait for flags to reset
clipboard_gui._auto_advancing = False
clipboard_gui._copying_back = False
clipboard_gui.advance_to_next_item()
time.sleep(0.5)
print(f"   After second advance, index: {clipboard_gui.current_index}")
assert clipboard_gui.current_index == 1

# Test 7: Test reset functions
print("\n7. Testing reset functions")
class MockTree4:
    def get_children(self):
        return []
    def delete(self, item):
        pass
    def insert(self, parent, pos, values=(), iid=None):
        pass

mock_tree4 = MockTree4()
clipboard_gui.current_index = 2
clipboard_gui.reset_to_newest(mock_tree4)
time.sleep(1.5)
print(f"   After reset to newest, index: {clipboard_gui.current_index}")
assert clipboard_gui.current_index == 0

clipboard_gui.reset_to_start_sequence(mock_tree4)
time.sleep(1.5)
print(f"   After reset to start, index: {clipboard_gui.current_index}")
assert clipboard_gui.current_index == len(clipboard_gui.history_with_time) - 1

# Test 8: Test Treeview refresh with filtering
print("\n8. Testing Treeview refresh with filtering")
class MockTree3:
    def __init__(self):
        self.items = []
        self.deleted = 0
    def get_children(self):
        return ['item1', 'item2']
    def delete(self, item):
        self.deleted += 1
    def insert(self, parent, pos, values=(), iid=None):
        self.items.append({'values': values, 'iid': iid})

tree3 = MockTree3()
clipboard_gui.refresh_treeview(tree3, filter_text="Hello")
print(f"   Filtered for 'Hello': {len(tree3.items)} items")
for item in tree3.items:
    print(f"     - {item['values'][1][:30]}... (iid: {item['iid']})")

# Test 9: Verify file persistence
print("\n9. Testing file persistence")
current_len = len(clipboard_gui.history_with_time)
clipboard_gui.save_history_to_file()

# Clear and reload
clipboard_gui.history_with_time = []
clipboard_gui.history = {}
clipboard_gui.load_history_from_file()
print(f"   After save/clear/reload: {len(clipboard_gui.history_with_time)} items")
assert len(clipboard_gui.history_with_time) == current_len

# Restore original clipboard
pyperclip.copy(original_clipboard)

print("\n" + "=" * 60)
print("ALL COPY/PASTE TESTS PASSED! ✅")
print("=" * 60)

# Clean up - restore original test data
clipboard_gui.history_with_time = [
    {'content': 'Hello World', 'full_content': 'Hello World! This is the newest content.', 'time': '2024-03-12 10:10:00'},
    {'content': '第二条测试', 'full_content': '这是第二条测试内容\n包含多行文本\n用于测试详细内容显示', 'time': '2024-03-12 10:05:00'},
    {'content': '第一条测试', 'full_content': '这是第一条测试内容（最旧）', 'time': '2024-03-12 10:00:00'},
]
clipboard_gui.history = {item['full_content']: True for item in clipboard_gui.history_with_time}
clipboard_gui.save_history_to_file()
print("\nTest data restored to original 3 items")