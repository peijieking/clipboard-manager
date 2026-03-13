import keyboard
import time
import threading
from ctypes import windll

print("Testing is_replaying behavior in detail!")
print("=" * 80)

# Global counters
hook_call_count = 0
direct_callback_count = 0
simulated_keys_seen = []

# Save original functions
original_direct_callback = keyboard._listener.direct_callback
original_send = keyboard.send

def debug_direct_callback(event):
    global direct_callback_count
    direct_callback_count += 1
    ir = keyboard._listener.is_replaying
    if ir:
        simulated_keys_seen.append((event.name, event.event_type))
        print(f"  [DIRECT-{direct_callback_count}] {event.name} {event.event_type}, is_replaying={ir}  -->  SIMULATED, passing through")
    else:
        print(f"  [DIRECT-{direct_callback_count}] {event.name} {event.event_type}, is_replaying={ir}  -->  REAL, processing")
    result = original_direct_callback(event)
    print(f"  [DIRECT-{direct_callback_count}] result={result}")
    return result

# Patch direct_callback
keyboard._listener.direct_callback = debug_direct_callback

ctrl_held = False
processing = False
v_pressed = False

def hook_callback(event):
    global ctrl_held, processing, v_pressed, hook_call_count
    
    ir = keyboard._listener.is_replaying
    hook_call_count += 1
    
    # Check if this is our own simulated key
    if ir:
        print(f"[HOOK-{hook_call_count}] {event.name} {event.event_type}, is_replaying={ir}  -->  LETTING SIMULATED PASS")
        return True
    
    # Track Ctrl key
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        print(f"[HOOK-{hook_call_count}] Ctrl state: {ctrl_held}")
        return True
    
    # Handle V key
    if event.name == 'v':
        print(f"[HOOK-{hook_call_count}] V {event.event_type}, ctrl_held={ctrl_held}, processing={processing}, v_pressed={v_pressed}")
        
        if event.event_type == 'down':
            if v_pressed:
                print(f"  --> V already pressed, SUPPRESS")
                return False
            
            if ctrl_held and not processing:
                v_pressed = True
                processing = True
                print(f"  --> Ctrl+V DETECTED!")
                
                def do_paste():
                    global processing, v_pressed
                    print(f"\n  [THREAD] Starting paste operation")
                    
                    # Check is_replaying before send
                    print(f"  [THREAD] Before send: is_replaying={keyboard._listener.is_replaying}")
                    
                    # Use press_and_release which calls send() internally
                    print(f"  [THREAD] Calling press_and_release('ctrl+v')")
                    keyboard.press_and_release('ctrl+v')
                    
                    print(f"  [THREAD] After send: is_replaying={keyboard._listener.is_replaying}")
                    
                    time.sleep(0.1)
                    processing = False
                    v_pressed = False
                    print(f"  [THREAD] Done, processing=False\n")
                
                threading.Thread(target=do_paste, daemon=True).start()
                print(f"  --> Returning False to SUPPRESS original V")
                return False
        else:
            v_pressed = False
    
    return True

# Test if we can detect simulated keys
def test_send_behavior():
    print("\n--- Testing send() behavior ---")
    print(f"Before manual send: is_replaying={keyboard._listener.is_replaying}")
    
    # Manually check what send does
    keyboard._listener.is_replaying = True
    print(f"After manual set: is_replaying={keyboard._listener.is_replaying}")
    
    keyboard._listener.is_replaying = False
    print(f"After manual reset: is_replaying={keyboard._listener.is_replaying}")
    
    # Let's check if send() works properly
    print("\nSending a test key (shift) - shouldn't trigger anything...")
    keyboard.send('shift')
    print(f"Simulated keys seen: {simulated_keys_seen}")
    print("--- End test ---\n")

# Run test
test_send_behavior()

# Install hook with suppress=True
hook = keyboard.hook(hook_callback, suppress=True)
print("\nHook installed with suppress=True")
print("Now open Notepad and press Ctrl+V to test!")
print("Press ESC to exit...\n")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    keyboard._listener.direct_callback = original_direct_callback
    print(f"\n\nSummary:")
    print(f"  Hook calls: {hook_call_count}")
    print(f"  Direct callback calls: {direct_callback_count}")
    print(f"  Simulated keys seen: {simulated_keys_seen}")
    print("Done!")
