import keyboard
import time

# Test: Using hook with suppress=True and conditional blocking
print("Test: Using keyboard.hook() with suppress=True")
print("Press 'a' - should be blocked")
print("Press 'b' - should pass through")
print("Press ESC to exit\n")

def test_hook(event):
    if event.name == 'a' and event.event_type == 'down':
        print(f"Blocked 'a'")
        return True  # Processed, but suppress will block it
    elif event.name == 'b' and event.event_type == 'down':
        print(f"Passed 'b' through")
        keyboard.press('b')  # Manually pass through
        return False
    elif event.name == 'esc':
        return False
    return True

# The suppress parameter in hook() will suppress ALL keys unless we manually pass them through
# This is different from what I thought before
hook1 = keyboard.hook(test_hook, suppress=True)

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook1)
    print("\nDone!")
