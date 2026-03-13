import keyboard
import time

# Simple test to verify suppress behavior
print("Test: hook with suppress=True - returning False should suppress")
print("=" * 60)
print("Press 'a' - should be SUPPRESSED")
print("Press 'b' - should pass through")
print("Press ESC to exit")

def test_hook(event):
    if event.name == 'a' and event.event_type == 'down':
        print(f"Caught 'a', returning False to SUPPRESS")
        return False
    elif event.name == 'b' and event.event_type == 'down':
        print(f"Caught 'b', returning True to PASS THROUGH")
        return True
    return True  # Allow other keys

hook = keyboard.hook(test_hook, suppress=True)
try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
