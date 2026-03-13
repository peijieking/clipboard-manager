import keyboard
import time
import keyboard._winkeyboard as winkey

print("=== Deep debug of the callback chain ===")

# Let's patch direct_callback
original_dc = keyboard._listener.direct_callback

def patched_dc(event):
    print(f"DIRECT CALLBACK: {event.name} {event.event_type}")
    result = original_dc(event)
    print(f"  -> returned {result}")
    return result

keyboard._listener.direct_callback = patched_dc

# Also patch process_key in winkey
# Let's look at what callback prepare_intercept is using
import inspect
prepare_source = inspect.getsource(winkey.prepare_intercept)
print("prepare_intercept has callback parameter:", "callback" in prepare_source[:500])

# Let's check if we can get the closure of process_key
print("\nLet's trace the actual callback being used...")

# Start listener
keyboard._listener.start_if_necessary()
time.sleep(0.5)

# Now check what callback was passed to prepare_intercept
# Let's check the thread stack
import threading
import sys

def get_thread_stacks():
    for tid, frame in sys._current_frames().items():
        if tid == keyboard._listener.listening_thread.ident:
            print(f"\nListener thread stack (tid={tid}):")
            import traceback
            stack = traceback.extract_stack(frame)
            for s in stack[-10:]:
                print(f"  {s.filename}:{s.lineno} - {s.name}")

get_thread_stacks()

# Let's check what functions are being called in the winkey module
print("\nChecking if prepare_intercept set the hook...")
# Let's call prepare_intercept and see
import ctypes
user32 = ctypes.WinDLL('user32', use_last_error=True)

# Let's check if there's a keyboard hook
# We can enumerate windows hooks, but it's complex
# Let's instead check if we can find keyboard_hook
print("\nChecking module dict for keyboard_hook:")
import gc
for obj in gc.get_objects():
    if hasattr(obj, '__name__') and 'keyboard' in str(obj.__name__).lower() and 'hook' in str(obj).lower():
        print(f"  Found: {obj}")

# Let's check low_level_keyboard_handler
print("\nLooking for low_level_keyboard_handler:")
for name in dir(winkey):
    if 'handler' in name.lower():
        print(f"  {name}")

print("\nLet's test if hook works! Press a key... (5s timeout)")

def test_hook(event):
    print(f"TEST HOOK: {event.name} {event.event_type}")
    return True

remove = keyboard.hook(test_hook, suppress=True)
print(f"Hook added, blocking_hooks = {keyboard._listener.blocking_hooks}")

time.sleep(5)
remove()
