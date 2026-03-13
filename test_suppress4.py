import keyboard
import time
import threading

# Test to verify the suppress mechanism for Ctrl+V
print("Testing Ctrl+V suppress mechanism")
print("=" * 60)

ctrl_held = False
v_pressed = False
processing = False

def hook_callback(event):
    global ctrl_held, v_pressed, processing
    
    # Track Ctrl key state
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        return True  # Don't suppress Ctrl
    
    # Track V key state
    if event.name == 'v':
        if event.event_type == 'down':
            if v_pressed:
                return False  # Already processing
            v_pressed = True
            
            if ctrl_held and not processing:
                print("Ctrl+V DETECTED - should SUPPRESS and simulate!")
                processing = True
                
                def simulate_paste():
                    global processing
                    time.sleep(0.05)
                    print("Simulating paste with HELLO...")
                    # Instead of sending Ctrl+V, we would do our own paste
                    keyboard.write("HELLO")
                    time.sleep(0.1)
                    processing = False
                    v_pressed = False
                
                threading.Thread(target=simulate_paste, daemon=True).start()
                return False  # SUPPRESS the original
        else:
            v_pressed = False
    
    return True  # Allow all other keys

print("Test: Ctrl+V should be suppressed and write 'HELLO' instead")
print("Press ESC to exit")

hook = keyboard.hook(hook_callback, suppress=True)
try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
