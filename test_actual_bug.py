"""
Test to verify the actual bug - we need to trace what happens when we
use keyboard.send() and see if our hook catches the simulated keys.
"""
import keyboard
import time
import threading

# Initialize
keyboard.unhook_all()
time.sleep(0.1)

print("=== Test: Does keyboard.send()'s simulated keys get caught by our hook? ===")

events_caught = []
ctrl_held = False

def our_hook(event):
    global ctrl_held
    # Track Ctrl state
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        ctrl_held = (event.event_type == 'down')
        print(f"  Ctrl state: {ctrl_held}")
        return True
    
    if event.name == 'v':
        events_caught.append((time.time(), event.event_type, keyboard._listener.is_replaying))
        status = "REPLAY" if keyboard._listener.is_replaying else "USER"
        print(f"  CAUGHT: v {event.event_type} - is_replaying={keyboard._listener.is_replaying} [{status}]")
    return True

keyboard.hook(our_hook, suppress=True)
time.sleep(0.1)

print("\n--- Test 1: Using keyboard.send() directly ---")
events_caught.clear()

print("  Calling keyboard.send('v')...")
keyboard.send('v')
time.sleep(0.1)

if events_caught:
    print(f"  ✓ BUG: Our hook caught {len(events_caught)} events from send()!")
else:
    print(f"  ✗ send() events were properly filtered")

print("\n--- Test 2: Manual simulation of what send() does ---")
events_caught.clear()

# This is EXACTLY what keyboard.send() does
print("  Manually doing: is_replaying=True -> send v -> is_replaying=False")
keyboard._listener.is_replaying = True
print(f"  Set is_replaying=True: {keyboard._listener.is_replaying}")

# Send v using keyboard's internal function
import keyboard._winkeyboard as wk
wk.press(47)  # v key scan code
wk.release(47)
print(f"  Sent v via _winkeyboard")

keyboard._listener.is_replaying = False
print(f"  Set is_replaying=False: {keyboard._listener.is_replaying}")

time.sleep(0.1)

if events_caught:
    print(f"  ✓ BUG confirmed: Our hook caught {len(events_caught)} events!")
    for t, typ, repl in events_caught:
        print(f"    - {t%100:.4f}: {typ}, is_replaying={repl}")
else:
    print(f"  ✗ Events were properly filtered")

# Now let's check the hook chain order
print("\n--- Test 3: Understanding the hook chain ---")
print(f"  blocking_hooks count: {len(keyboard._listener.blocking_hooks)}")

# Let's monkey-patch to see the flow
original_direct = keyboard._listener.direct_callback

def traced_direct(event):
    if event.name == 'v':
        print(f"  direct_callback: is_replaying={keyboard._listener.is_replaying}")
    return original_direct(event)

keyboard._listener.direct_callback = traced_direct

print("\n--- Test 4: Let's trace the ACTUAL problem with Ctrl+V ---")
events_caught.clear()

# Now let's simulate what happens when we want to do:
# User presses Ctrl+V -> we suppress it -> send V ourselves

# First, let's check if we can detect the difference between user and simulated keys
print("\n--- Checking event source ---")

# Let's see what attributes the event has
def trace_event(event):
    if event.name == 'v':
        print(f"  Event: {event.name} {event.event_type}, device={event.device}, "
              f"scan_code={event.scan_code}, modifiers={event.modifiers}")
    return True

keyboard.hook(trace_event, suppress=True)

print("\nNow press and release Ctrl+V manually (I'll detect it)...")
start_time = time.time()
while time.time() - start_time < 3:
    time.sleep(0.01)

print("\nDone! Now let's try to understand the issue better.")

# The REAL problem might be different - let's check the all() function behavior
print("\n" + "="*60)
print("ANALYZING THE all() FUNCTION SHORT CIRCUIT ISSUE")
print("="*60)

print("\nLet's check how many blocking hooks there are and what order:")
for i, hook in enumerate(keyboard._listener.blocking_hooks):
    print(f"  Hook {i}: {hook}")

# Let's see what happens in direct_callback
print("\nSource code of critical section:")
print("""
    def direct_callback(self, event):
        if self.is_replaying:
            return True  # Line 233
        
        if not all(hook(event) for hook in self.blocking_hooks):
            return False  # Line 236-237
""")

print("\nKEY INSIGHT: The all() function SHORT-CIRCUITS!")
print("If our hook returns False (to suppress), subsequent hooks are NOT called!")
print("But what's the order of hooks? Let's check...")

# Let's check what's in blocking_hooks
print("\nblocking_hooks contents:")
for h in keyboard._listener.blocking_hooks:
    print(f"  {h}")

# Cleanup
keyboard.unhook_all()

print("\nLet me check if there's a hotkey system hook...")
print("Let's look at the order of hooks more carefully...")
