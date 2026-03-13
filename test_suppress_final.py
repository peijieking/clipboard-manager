import keyboard
import time
import threading

print("Testing the CORRECT suppress pattern!")
print("=" * 60)
print("When you press Ctrl+V:")
print("1. Original Ctrl+V should be SUPPRESSED")
print("2. We'll simulate our own Ctrl+V (using send/press_and_release)")
print("3. Our simulated Ctrl+V should PASS THROUGH because is_replaying=True")
print("4. You should see paste happen ONCE")
print("Press ESC to exit\n")

ctrl_held = False
processing = False

def hook_callback(event):
    global ctrl_held, processing
    
    # CRITICAL: Let our own simulated keys pass through
    if keyboard._listener.is_replaying:
        return True
    
    # Track Ctrl state
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        return True
    
    # Handle V down with Ctrl held
    if event.name == 'v' and event.event_type == 'down' and ctrl_held:
        if processing:
            return False  # Still processing, suppress
        
        print(f"\nCtrl+V DETECTED at {time.time():.3f}")
        processing = True
        
        def do_auto_paste():
            global processing
            print(f"  Starting auto-paste thread at {time.time():.3f}")
            
            # Here we would advance to next item
            print("  Advancing to next clipboard item...")
            
            # Small delay to ensure original is suppressed
            time.sleep(0.05)
            
            # Simulate the paste - this sets is_replaying=True internally
            print(f"  Sending simulated Ctrl+V at {time.time():.3f}")
            keyboard.press_and_release('ctrl+v')
            print(f"  Sent simulated Ctrl+V at {time.time():.3f}")
            
            time.sleep(0.1)
            processing = False
            print(f"  Done processing at {time.time():.3f}")
        
        threading.Thread(target=do_auto_paste, daemon=True).start()
        return False  # SUPPRESS original
    
    # Handle V up
    if event.name == 'v' and event.event_type == 'up':
        return True
    
    return True  # Allow all other keys

# CRITICAL: Must set suppress=True
hook = keyboard.hook(hook_callback, suppress=True)

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
