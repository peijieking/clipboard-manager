"""Find the actual problem!"""
import keyboard
import time
import threading

print("=" * 60)
print("TEST: What happens when we suppress and resend Ctrl+V?")
print("=" * 60)

keyboard.unhook_all()
time.sleep(0.1)
keyboard._listener.start_if_necessary()

# Track what's happening
call_count = 0
is_suppressing = False
v_press_count = 0

def debug_hook(event):
    global call_count, is_suppressing, v_press_count
    
    if event.name not in ['v', 'ctrl', 'left ctrl', 'right ctrl']:
        return True
    
    call_count += 1
    is_replay = keyboard._listener.is_replaying
    status = "REPLAY" if is_replay else "USER"
    
    print(f"[{call_count:3d}] {event.name:10s} {event.event_type:5s} | is_replaying={is_replay!r:5s} | status={status}")
    
    # When we see V down and Ctrl is held, simulate what we do
    if event.name == 'v' and event.event_type == 'down' and not is_replay:
        # Check if Ctrl is held
        ctrl_held = any(keyboard.is_pressed(x) for x in ['ctrl', 'left ctrl', 'right ctrl'])
        if ctrl_held:
            v_press_count += 1
            print(f"      >>> DETECTED Ctrl+V #{v_press_count}")
            
            if v_press_count == 1:
                # This is the first one - we want to suppress and resend
                print("      >>> SUPPRESSING and will resend...")
                is_suppressing = True
                
                def resend():
                    global is_suppressing
                    print("      >>> RESENDING V...")
                    
                    # What keyboard library does
                    keyboard._listener.is_replaying = True
                    print(f"      >>> Set is_replaying=True: {keyboard._listener.is_replaying}")
                    
                    keyboard.press_and_release('v')
                    
                    # Immediate reset - does this cause the problem?
                    keyboard._listener.is_replaying = False
                    print(f"      >>> Set is_replaying=False: {keyboard._listener.is_replaying}")
                    
                    time.sleep(0.05)
                    is_suppressing = False
                    print("      >>> RESEND COMPLETE")
                
                threading.Thread(target=resend, daemon=True).start()
                print("      >>> Returning False to SUPPRESS!")
                return False
    
    return True

keyboard.hook(debug_hook, suppress=True)
print("Hook installed!")
print("\nNow let's simulate a Ctrl+V press...")
time.sleep(0.5)

# Simulate what happens: Ctrl held, V pressed
import ctypes

print("\n" + "=" * 60)
print("Simulating Ctrl+V sequence...")
print("=" * 60)

# Press Ctrl
ctypes.windll.user32.keybd_event(0x11, 0, 0, 0)  # Ctrl down
time.sleep(0.01)

# Press V
v_press_count = 0
call_count = 0
print("\n--- Pressing V ---")
ctypes.windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
time.sleep(0.01)
ctypes.windll.user32.keybd_event(0x56, 0, 2, 0)  # V up
time.sleep(0.01)

# Release Ctrl
ctypes.windll.user32.keybd_event(0x11, 0, 2, 0)  # Ctrl up

time.sleep(0.3)

print("\n" + "=" * 60)
print(f"RESULTS: v_press_count={v_press_count}")
print("=" * 60)

if v_press_count > 1:
    print("!!! BUG CONFIRMED: Our resend was caught as user input!")
elif v_press_count == 1:
    print("✓ OK: Resend was NOT caught as user input")
else:
    print("??? No V presses detected")

# Cleanup
keyboard.unhook_all()

# Let's check the direct_callback more carefully
print("\n" + "=" * 60)
print("Checking direct_callback flow...")
print("=" * 60)

# Let's trace what direct_callback actually does
original_direct = keyboard._listener.direct_callback

def traced_direct(event):
    if event.name == 'v':
        print(f"  direct_callback: event={event.name} {event.event_type}, is_replaying={keyboard._listener.is_replaying}")
    result = original_direct(event)
    if event.name == 'v':
        print(f"  direct_callback returns: {result}")
    return result

keyboard._listener.direct_callback = traced_direct

# Now test with keyboard.send()
keyboard.unhook_all()

events = []
def test_hook(event):
    if event.name == 'v':
        events.append((event.event_type, keyboard._listener.is_replaying))
        print(f"  test_hook got: {event.event_type}, is_replaying={keyboard._listener.is_replaying}")
    return True

keyboard.hook(test_hook, suppress=True)
time.sleep(0.1)

print("\nTesting keyboard.send('v')...")
events.clear()
keyboard.send('v')
time.sleep(0.1)
print(f"Events seen: {events}")

print("\nTesting with manual is_replaying control...")
events.clear()

keyboard._listener.is_replaying = True
print(f"Set is_replaying=True: {keyboard._listener.is_replaying}")

# Send directly using ctypes
ctypes.windll.user32.keybd_event(0x56, 0, 0, 0)
ctypes.windll.user32.keybd_event(0x56, 0, 2, 0)

# What if we reset IMMEDIATELY?
keyboard._listener.is_replaying = False
print(f"Set is_replaying=False: {keyboard._listener.is_replaying}")

time.sleep(0.1)
print(f"Events seen: {events}")

# Now with delay
print("\nTesting with DELAYED reset...")
events.clear()

keyboard._listener.is_replaying = True
print(f"Set is_replaying=True: {keyboard._listener.is_replaying}")

ctypes.windll.user32.keybd_event(0x56, 0, 0, 0)
ctypes.windll.user32.keybd_event(0x56, 0, 2, 0)

def reset():
    time.sleep(0.05)
    keyboard._listener.is_replaying = False
    print(f"Set is_replaying=False (delayed): {keyboard._listener.is_replaying}")

threading.Thread(target=reset, daemon=True).start()

time.sleep(0.2)
print(f"Events seen: {events}")

keyboard.unhook_all()
