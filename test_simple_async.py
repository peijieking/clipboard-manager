"""
Simple test to prove the async nature of Windows hooks
"""
import keyboard
import time
import threading

events_seen = []
original_is_replaying = []

def tracking_hook(event):
    events_seen.append((time.time(), event, keyboard._listener.is_replaying))
    print(f"  [EVENT] {event}, is_replaying={keyboard._listener.is_replaying}")
    return True

keyboard.hook(tracking_hook, suppress=True)

print("Test: sending a key...")
start = time.time()

keyboard._listener.is_replaying = True
print(f"  [SEND] Set is_replaying=True at {time.time()-start:.4f}s")

# Send the key
keyboard.press_and_release('a')

print(f"  [SEND] Done sending at {time.time()-start:.4f}s")
keyboard._listener.is_replaying = False
print(f"  [SEND] Set is_replaying=False at {time.time()-start:.4f}s")

# Wait and see when events arrive
time.sleep(0.1)
print(f"\nTotal events seen: {len(events_seen)}")
for t, event, ir in events_seen:
    print(f"  t={t-start:.4f}s: {event}, is_replaying={ir}")

print("\n" + "="*50)
print("Now testing with DELAYED reset...")
print("="*50)

events_seen = []
start = time.time()

keyboard._listener.is_replaying = True
print(f"  [SEND] Set is_replaying=True at {time.time()-start:.4f}s")

# Send the key
keyboard.press_and_release('b')

print(f"  [SEND] Done sending at {time.time()-start:.4f}s")

# Delayed reset
def reset():
    time.sleep(0.05)
    keyboard._listener.is_replaying = False
    print(f"  [SEND] Set is_replaying=False at {time.time()-start:.4f}s")

threading.Thread(target=reset, daemon=True).start()

# Wait and see when events arrive
time.sleep(0.15)
print(f"\nTotal events seen: {len(events_seen)}")
for t, event, ir in events_seen:
    print(f"  t={t-start:.4f}s: {event}, is_replaying={ir}")
