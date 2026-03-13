import sys
sys.path.insert(0, '.')
import clipboard_gui
import re
import os

print("=" * 60)
print("Full Functionality Test for Clipboard Manager")
print("=" * 60)

# Reset globals
clipboard_gui.history_with_time = []
clipboard_gui.history = {}

# Test 1: File loading
print("\n[Test 1] File Loading")
clipboard_gui.load_history_from_file()
print(f"  Loaded {len(clipboard_gui.history_with_time)} items")
assert len(clipboard_gui.history_with_time) == 3, f"Expected 3 items, got {len(clipboard_gui.history_with_time)}"
print("  PASSED!")

# Test 2: Check order (newest first)
print("\n[Test 2] History Order Check")
assert clipboard_gui.history_with_time[0]['time'] == "2024-03-12 10:10:00", "First item should be newest"
assert clipboard_gui.history_with_time[-1]['time'] == "2024-03-12 10:00:00", "Last item should be oldest"
print(f"  Order correct: newest={clipboard_gui.history_with_time[0]['time']}, oldest={clipboard_gui.history_with_time[-1]['time']}")
print("  PASSED!")

# Test 3: Save and reload
print("\n[Test 3] Save and Reload")
original = clipboard_gui.history_with_time.copy()
clipboard_gui.save_history_to_file()

clipboard_gui.history_with_time = []
clipboard_gui.history = {}
clipboard_gui.load_history_from_file()

assert len(original) == len(clipboard_gui.history_with_time), "Item count mismatch after save/reload"
for i in range(len(original)):
    assert original[i]['time'] == clipboard_gui.history_with_time[i]['time'], f"Item {i} time mismatch"
    assert original[i]['full_content'] == clipboard_gui.history_with_time[i]['full_content'], f"Item {i} content mismatch"
print("  Save/Reload works correctly")
print("  PASSED!")

# Test 4: Search functionality
print("\n[Test 4] Search Functionality")
class MockTree:
    def __init__(self):
        self.children = []
    def get_children(self):
        return self.children
    def delete(self, item):
        pass
    def insert(self, parent, pos, values=(), iid=None):
        self.children.append({'values': values, 'iid': iid})

tree = MockTree()
clipboard_gui.refresh_treeview(tree)
print(f"  Full tree has {len(tree.children)} items")

tree2 = MockTree()
clipboard_gui.refresh_treeview(tree2, "Hello")
print(f"  Search 'Hello' returns {len(tree2.children)} items")
assert len(tree2.children) == 1, "Expected 1 match for 'Hello'"

tree3 = MockTree()
clipboard_gui.refresh_treeview(tree3, "测试")
print(f"  Search '测试' returns {len(tree3.children)} items")
assert len(tree3.children) == 2, "Expected 2 matches for '测试'"

tree4 = MockTree()
clipboard_gui.refresh_treeview(tree4, "测试.*内容", use_regex=True)
print(f"  Regex '测试.*内容' returns {len(tree4.children)} items")
assert len(tree4.children) == 2, "Expected 2 matches for regex"
print("  PASSED!")

# Test 5: Treeview iid mapping
print("\n[Test 5] Treeview iid Mapping")
tree5 = MockTree()
clipboard_gui.refresh_treeview(tree5, "测试")
for child in tree5.children:
    iid = int(child['iid'])
    assert 0 <= iid < len(clipboard_gui.history_with_time), f"Invalid iid: {iid}"
    item = clipboard_gui.history_with_time[iid]
    assert "测试" in item['full_content'], f"Item {iid} should contain '测试'"
print(f"  iid mapping correct for filtered results")
print("  PASSED!")

# Test 6: Clear history
print("\n[Test 6] Clear History")
class MockDetail:
    def delete(self, *args):
        pass
    def insert(self, *args):
        pass

class MockTree2:
    def get_children(self):
        return ['item1', 'item2']
    def delete(self, item):
        pass

mock_tree = MockTree2()
mock_detail = MockDetail()

original_len = len(clipboard_gui.history_with_time)
clipboard_gui.clear_history(mock_tree, mock_detail)
assert len(clipboard_gui.history_with_time) == 0, "History should be empty after clear"
assert len(clipboard_gui.history) == 0, "History dict should be empty after clear"
print(f"  Clear works: {original_len} -> {len(clipboard_gui.history_with_time)} items")
print("  PASSED!")

# Restore test data
print("\n[Restore] Restoring test data...")
clipboard_gui.history_with_time = [
    {'content': 'Hello World', 'full_content': 'Hello World! This is the newest content.', 'time': '2024-03-12 10:10:00'},
    {'content': '第二条测试', 'full_content': '这是第二条测试内容\n包含多行文本\n用于测试详细内容显示', 'time': '2024-03-12 10:05:00'},
    {'content': '第一条测试', 'full_content': '这是第一条测试内容（最旧）', 'time': '2024-03-12 10:00:00'},
]
clipboard_gui.history = {item['full_content']: True for item in clipboard_gui.history_with_time}
clipboard_gui.save_history_to_file()
print("  Test data restored!")

print("\n" + "=" * 60)
print("ALL TESTS PASSED! ✅")
print("=" * 60)
