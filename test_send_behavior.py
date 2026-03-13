"""
Test the actual behavior of keyboard.send()
"""
import keyboard
import time
import threading

# Patch to track is_replaying changes
original_send = keyboard.send

is_replay_log = []

def track_is_replay(why):
    is_replay_log.append((time.time(), why, keyboard._listener.is_replaying))

def patched_send(hotkey, do_press=True, do_release=True):
    track_is_replay("before_send")
    result = original_send(hotkey, do_press, do_release)
    track_is_replay("after_send")
    return result

keyboard.send = patched_send
keyboard.press_and_release = patched_send

# Hook to see events
def event_hook(event):
    track_is_replay(f"event_{event.name}_{event.event_type}")
    print(f"  [EVENT] {event}, is_replay={keyboard._listener.is_replaying}")
    return True

keyboard.hook(event_hook, suppress=True)

# Test: send a key in another thread
def test_send():
    time.sleep(1)
    print("\n[TEST] Sending 'a'...")
    keyboard.send('a')
    print("[TEST] Send complete")
    
    # Give events time to arrive
    time.sleep(0.1)
    print("\n[TEST] Done waiting for events")

threading.Thread(target=test_send, daemon=True).start()

print("Running test... press ESC after test completes")
keyboard.wait('esc')

# Print log
print("\n" + "="*60)
print("is_replay LOG:")
print("="*60)
start_time = is_replay_log[0][0] if is_replay_log else 0
for t, why, ir in is_replay_log:
    print(f"  t={(t-start_time)*1000:.2f}ms: {why}, is_replay={ir}")
