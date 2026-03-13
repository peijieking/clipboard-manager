import keyboard
import time
import inspect

# Let's check what's happening with the listener
print("Checking keyboard listener setup...")

# Check if _os_keyboard.listen is using direct_callback
import keyboard._winkeyboard as winkey

# The issue: let's check what callback is passed to _os_keyboard.listen
print("\nChecking _KeyboardListener.listen:")
print(inspect.getsource(keyboard._listener.listen))

# Now let's check if prepare_intercept has been called
# Let's see what callback is actually registered
print("\nChecking prepare_intercept function:")
prepare_source = inspect.getsource(winkey.prepare_intercept)
# Find the callback usage
print("Looking for callback usage in process_key...")
import re
callback_match = re.search(r'return callback\(KeyboardEvent', prepare_source)
if callback_match:
    print(f"Found callback call at position: {callback_match.start()}")
    # Show surrounding lines
    lines = prepare_source.split('\n')
    for i, line in enumerate(lines):
        if 'return callback' in line:
            print(f"Line {i+1}: {line}")
            for j in range(max(0, i-5), min(len(lines), i+3)):
                print(f"  Line {j+1}: {lines[j]}")

# Let's check if our hook is being called
print("\n\n=== Testing hook call ===")
print("Press a key... (timeout 3 seconds)")

hook_called = []
def test_hook(event):
    hook_called.append(event)
    print(f"Hook called: {event.name} {event.event_type}")
    return True

remove = keyboard.hook(test_hook, suppress=True)
print(f"blocking_hooks: {keyboard._listener.blocking_hooks}")

# Now let's check what callback _winkeyboard has
print("\nChecking _winkeyboard module globals:")
for name in dir(winkey):
    if 'callback' in name.lower() and not name.startswith('_'):
        print(f"  {name}")

# Let's check if the listener thread has called prepare_intercept
time.sleep(0.5)

# Let's manually check what callback Windows is using
print("\nChecking if direct_callback is being used...")
# Check the callback closure in process_key
import ctypes

# Let's find the keyboard_hook
print(f"\nkeyboard_hook attribute exists: {'keyboard_hook' in dir(winkey)}")
