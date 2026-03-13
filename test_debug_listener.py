import keyboard
import time

# Monkey-patch to debug
original_direct_callback = keyboard._listener.direct_callback

def debug_direct_callback(event):
    print(f"direct_callback called: {event.name} {event.event_type}")
    print(f"  blocking_hooks count: {len(keyboard._listener.blocking_hooks)}")
    print(f"  is_replaying: {keyboard._listener.is_replaying}")
    result = original_direct_callback(event)
    print(f"  direct_callback returned: {result}")
    return result

# keyboard._listener.direct_callback = debug_direct_callback

print("Test 1: Check if listener is running")
print(f"  listening: {keyboard._listener.listening}")

print("\nTest 2: Install hook with suppress=True")
def my_hook(event):
    print(f"my_hook called: {event.name} {event.event_type}")
    return True

remove = keyboard.hook(my_hook, suppress=True)
print(f"  listening after hook: {keyboard._listener.listening}")
print(f"  blocking_hooks: {keyboard._listener.blocking_hooks}")

# Check what callback is registered in _winkeyboard
import keyboard._winkeyboard as winkey
print(f"\nTest 3: Check Windows hook")
print(f"  listener thread: {keyboard._listener.listening_thread if keyboard._listener.listening else 'Not running'}")

# Let's check the low_level_keyboard_handler callback
print("\nLet's look at what callback is being used...")
import inspect
# Find the process_key function and see what callback it uses
source = inspect.getsource(winkey.prepare_intercept)
print(source[:1000])
