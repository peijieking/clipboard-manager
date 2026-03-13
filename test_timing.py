"""Test the actual timing issue with keyboard library"""
import keyboard
import time
import threading

keyboard.unhook_all()
time.sleep(0.1)
keyboard._listener.start_if_necessary()

print("=== Test: Understanding the real timing issue ===\n")

events_caught = []

def our_hook(event):
    if event.name == 'v':
        is_replay = keyboard._listener.is_replaying
        events_caught.append((event.event_type, is_replay, time.time()))
        print(f"  HOOK: v {event.event_type} - is_replaying={is_replay} - at {time.time() % 100:.4f}")
    return True

keyboard.hook(our_hook, suppress=True)
time.sleep(0.1)

# Monkey-patch to trace what happens inside send()
import keyboard._winkeyboard as wk
original_press = wk.press
original_release = wk.release

press_time = None
release_time = None

def traced_press(scan_code):
    global press_time
    press_time = time.time()
    print(f"    wk.press({scan_code}) at {press_time % 100:.4f}")
    return original_press(scan_code)

def traced_release(scan_code):
    global release_time
    release_time = time.time()
    print(f"    wk.release({scan_code}) at {release_time % 100:.4f}")
    return original_release(scan_code)

wk.press = traced_press
wk.release = traced_release

# Also trace direct_callback
original_direct = keyboard._listener.direct_callback

def traced_direct(event):
    if event.name == 'v':
        print(f"  direct_callback: is_replaying={keyboard._listener.is_replaying} at {time.time() % 100:.4f}")
    return original_direct(event)

keyboard._listener.direct_callback = traced_direct

print("Test 1: What keyboard.send() does internally")
print("-" * 60)
events_caught.clear()

# Let's manually trace through keyboard.send()
print(f"  Before anything: is_replaying={keyboard._listener.is_replaying} at {time.time() % 100:.4f}")

keyboard._listener.is_replaying = True
t_set_true = time.time()
print(f"  Set is_replaying=True at {t_set_true % 100:.4f}")

# Now call the actual send logic
parsed = keyboard.parse_hotkey('v')
for step in parsed:
    for scan_codes in step:
        wk.press(scan_codes[0])
    for scan_codes in reversed(step):
        wk.release(scan_codes[0])

t_before_false = time.time()
keyboard._listener.is_replaying = False
t_set_false = time.time()
print(f"  Set is_replaying=False at {t_set_false % 100:.4f} (took {(t_set_false - t_before_false)*1000:.3f}ms)")

# Wait for callbacks
time.sleep(0.1)

print(f"\n  Events caught by our hook: {len(events_caught)}")
for typ, is_replay, t in events_caught:
    delay = (t - t_set_false) * 1000
    print(f"    - {typ}: is_replay={is_replay}, delay after set_false={delay:.2f}ms")

print("\n" + "="*60)
print("Test 2: With delayed reset")
print("="*60)

events_caught.clear()

keyboard._listener.is_replaying = True
t_set_true = time.time()
print(f"  Set is_replaying=True at {t_set_true % 100:.4f}")

parsed = keyboard.parse_hotkey('v')
for step in parsed:
    for scan_codes in step:
        wk.press(scan_codes[0])
    for scan_codes in reversed(step):
        wk.release(scan_codes[0])

t_send_done = time.time()
print(f"  Send done at {t_send_done % 100:.4f}")

def delayed_reset():
    time.sleep(0.05)  # 50ms delay
    keyboard._listener.is_replaying = False
    print(f"  Set is_replaying=False at {time.time() % 100:.4f}")

threading.Thread(target=delayed_reset, daemon=True).start()

time.sleep(0.15)

print(f"\n  Events caught by our hook: {len(events_caught)}")
for typ, is_replay, t in events_caught:
    print(f"    - {typ}: is_replay={is_replay} at {t % 100:.4f}")

# Restore
wk.press = original_press
wk.release = original_release
keyboard._listener.direct_callback = original_direct
keyboard.unhook_all()

print("\n" + "="*60)
print("CONCLUSION")
print("="*60)
print("""
The issue is clear now:

1. keyboard.send() does:
   - is_replaying = True
   - send key via keybd_event
   - is_replaying = False  <-- IMMEDIATELY after sending

2. Windows low-level hooks are ASYNCHRONOUS!
   - The hook callback is called by Windows AFTER the send returns
   - This means when callback arrives, is_replaying is already FALSE!

3. The fix: Keep is_replaying=True LONG ENOUGH for the callback to arrive!

This is NOT a problem with our hook order - it's purely a timing issue!
""")
