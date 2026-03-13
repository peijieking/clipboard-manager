import keyboard
import time
import keyboard._winkeyboard as winkey

print("=== Debugging the hook mechanism ===")

# Check if listener is running
print(f"Listener listening: {keyboard._listener.listening}")

# Let's manually check what's happening
import ctypes
from ctypes import wintypes, CFUNCTYPE

# Check if the hook is set by looking at module variables
print("\n_winkeyboard module attributes after import:")
for attr in dir(winkey):
    if 'hook' in attr.lower() or 'callback' in attr.lower():
        print(f"  {attr}")

# Now start the listener
keyboard._listener.start_if_necessary()
time.sleep(0.2)

print(f"\nAfter start_if_necessary:")
print(f"Listener listening: {keyboard._listener.listening}")

# Check winkey attributes again
print("\n_winkeyboard module attributes after start:")
for attr in dir(winkey):
    if 'hook' in attr.lower() or 'callback' in attr.lower():
        print(f"  {attr}")

# Let's check if keyboard_hook exists now
print(f"\nkeyboard_hook exists: {'keyboard_hook' in dir(winkey)}")

# Let's check the globals of the module
print("\nChecking module globals:")
import sys
mod = sys.modules['keyboard._winkeyboard']
print(f"Global vars with 'hook': {[k for k in mod.__dict__ if 'hook' in k.lower()]}")

# Let's trace through what listen does
print("\n=== Tracing listen call ===")

# Patch prepare_intercept to see if it's called
original_prepare = winkey.prepare_intercept
def debug_prepare(callback):
    print(f"prepare_intercept called with callback: {callback}")
    return original_prepare(callback)
winkey.prepare_intercept = debug_prepare

# Let's also check what listen does
print("\nSource of _winkeyboard.listen:")
import inspect
print(inspect.getsource(winkey.listen))

# Now let's check if the thread is actually processing messages
print(f"\nListener thread: {keyboard._listener.listening_thread}")
print(f"Thread alive: {keyboard._listener.listening_thread.is_alive()}")

# Let's check what function the thread is running
import threading
for t in threading.enumerate():
    if 'listen' in t.name.lower() or t is keyboard._listener.listening_thread:
        print(f"\nThread: {t.name}")
        print(f"  Target: {t._target}")
        print(f"  Args: {t._args}")
