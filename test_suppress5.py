import keyboard
import time
import threading

# Test to verify the complete suppress mechanism
print("Testing complete suppress mechanism with is_replaying")
print("=" * 60)

ctrl_held = False
processing = False

def hook_callback(event):
    global ctrl_held, processing
    
    # Don't process if we're in replay mode (sending our own keys)
    if keyboard._listener.is_replaying:
        return True
    
    # Track Ctrl key state
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        return True
    
    # Handle V key
    if event.name == 'v' and event.event_type == 'down':
        if ctrl_held and not processing:
            print("Ctrl+V DETECTED - SUPPRESSING original!")
            processing = True
            
            def simulate_paste():
                global processing
                time.sleep(0.05)
                print("Sending simulated Ctrl+V (should not trigger hook)")
                # This uses is_replaying internally
                keyboard.press_and_release('ctrl+v')
                time.sleep(0.1)
                processing = False
                print("Done")
            
            threading.Thread(target=simulate_paste, daemon=True).start()
            return False  # SUPPRESS
    
    return True  # Allow other keys

print("Test: Ctrl+V should be suppressed and re-sent (you should see paste once)")
print("Press ESC to exit")

hook = keyboard.hook(hook_callback, suppress=True)
try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
