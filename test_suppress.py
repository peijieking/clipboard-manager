import keyboard
import time

# Test 1: Using hook with return False
print("Test 1: Using keyboard.hook() - returning False")
print("Press 'a' - should NOT suppress")
print("Press ESC to continue to next test\n")

def test_hook(event):
    if event.name == 'a' and event.event_type == 'down':
        print(f"Hook caught 'a', returning False")
        return False  # Try to suppress
    return True

hook1 = keyboard.hook(test_hook)
keyboard.wait('esc')
keyboard.unhook(hook1)

# Test 2: Using hook_key with suppress
print("\nTest 2: Using keyboard.hook_key() with suppress=True")
print("Press 'a' - should suppress")
print("Press ESC to continue to next test\n")

def test_hook_key(event):
    if event.event_type == 'down':
        print(f"hook_key caught 'a', suppressing")

hook2 = keyboard.hook_key('a', test_hook_key, suppress=True)
keyboard.wait('esc')
keyboard.unhook(hook2)

# Test 3: Using block_key
print("\nTest 3: Using keyboard.block_key()")
print("Press 'a' - should be completely blocked")
print("Press ESC to exit\n")

blocker = keyboard.block_key('a')
keyboard.wait('esc')
keyboard.unhook(blocker)

print("\nDone!")
