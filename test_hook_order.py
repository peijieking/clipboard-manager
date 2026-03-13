"""
Test the order of hook callbacks and is_replaying check
"""
import keyboard
import time
import threading

original_direct_callback = keyboard._listener.direct_callback

def patched_direct_callback(event):
    """Patch to see what's happening"""
    print(f"  [DIRECT] is_replaying={keyboard._listener.is_replaying}, event={event}")
    result = original_direct_callback(event)
    print(f"  [DIRECT] result={result}")
    return result

keyboard._listener.direct_callback = patched_direct_callback

_event_count = 0

def test_hook1(event):
    global _event_count
    _event_count += 1
    print(f"  [HOOK1] #{_event_count}: event={event}, is_replaying={keyboard._listener.is_replaying}")
    return True

def test_hook2(event):
    print(f"  [HOOK2]: event={event}, is_replaying={keyboard._listener.is_replaying}")
    return True

keyboard.hook(test_hook1, suppress=True)
keyboard.hook(test_hook2, suppress=True)

print("Hooks installed. Testing...")
print("Press Ctrl+V to test, ESC to exit")

def send_test():
    time.sleep(2)
    print("\n--- Sending simulated V ---")
    keyboard._listener.is_replaying = True
    print(f"  Set is_replaying={keyboard._listener.is_replaying}")
    keyboard.press_and_release('v')
    print(f"  After send, is_replaying={keyboard._listener.is_replaying}")
    
    # Let's check what happens with a delay
    def check_later():
        time.sleep(0.1)
        print(f"  100ms after send, is_replaying={keyboard._listener.is_replaying}")
    threading.Thread(target=check_later, daemon=True).start()

threading.Thread(target=send_test, daemon=True).start()

keyboard.wait('esc')
