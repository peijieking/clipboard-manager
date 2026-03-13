"""Test script to verify the recursion bug in keyboard library"""
import keyboard
import time
import threading

# Initialize listener
keyboard._listener.start_if_necessary()

print("Testing keyboard library recursion issue...")
print(f"Listener is_replaying: {keyboard._listener.is_replaying}")

event_count = 0
simulated_events = 0

def test_hook(event):
    global event_count, simulated_events
    event_count += 1
    
    # Check if this is an injected event (we need to check the flags in Windows hook)
    # For now, let's just count
    
    print(f"Event: {event.name} {event.event_type}, is_replaying={keyboard._listener.is_replaying}")
    return True

# Set up hook
keyboard.hook(test_hook, suppress=True)

# Now test sending a key
print("\n--- Test 1: Sending 'a' key ---")
time.sleep(0.5)

# Set is_replaying manually before send
keyboard._listener.is_replaying = True
print(f"Before send, is_replaying={keyboard._listener.is_replaying}")

# Send the key
keyboard.send('a')

print(f"After send, is_replaying={keyboard._listener.is_replaying}")
time.sleep(0.1)  # Wait for events to propagate
print(f"Event count: {event_count}")

# Reset
event_count = 0
time.sleep(0.5)

print("\n--- Test 2: Delayed reset of is_replaying ---")
keyboard._listener.is_replaying = True
print(f"Before send, is_replaying={keyboard._listener.is_replaying}")

# Send without resetting
keyboard.send('a', do_press=True, do_release=False)
time.sleep(0.01)
keyboard.send('a', do_press=False, do_release=True)

print(f"Immediately after send, is_replaying={keyboard._listener.is_replaying}")
time.sleep(0.1)
keyboard._listener.is_replaying = False
print(f"After delay, is_replaying={keyboard._listener.is_replaying}")
print(f"Event count: {event_count}")

print("\n--- Test complete ---")
print("Now press Ctrl+C to exit")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nExiting")
