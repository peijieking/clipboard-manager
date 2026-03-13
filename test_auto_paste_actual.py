import keyboard
import time
import threading

print("Testing actual auto-paste behavior!")
print("=" * 60)
print("Open a text editor and press Ctrl+V")
print("The first Ctrl+V should paste: FIRST_ITEM")
print("The second Ctrl+V should paste: SECOND_ITEM")
print("The third Ctrl+V should paste: THIRD_ITEM")
print("Press ESC to exit\n")

# Simulated clipboard history
history = [
    "FIRST_ITEM (newest)",
    "SECOND_ITEM", 
    "THIRD_ITEM (oldest)"
]
current_index = 0
paste_sequence_started = False
auto_advance_enabled = True

ctrl_held = False
v_pressed = False
processing = False

def simulate_copy_to_clipboard(text):
    """Simulate copying text to clipboard"""
    print(f"  📋 Copying to clipboard: {text}")

def hook_callback(event):
    global ctrl_held, v_pressed, processing, current_index, paste_sequence_started
    
    # Let our own simulated keys pass through
    if keyboard._listener.is_replaying:
        print(f"  ⏭️ Letting simulated key pass: {event.name} {event.event_type}")
        return True
    
    # Track Ctrl key state
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        return True
    
    # Handle V key
    if event.name == 'v':
        if event.event_type == 'down':
            if v_pressed:
                print(f"  ⛔ V already pressed, suppressing")
                return False
            
            if ctrl_held and auto_advance_enabled and not processing:
                v_pressed = True
                processing = True
                
                print(f"\n✅ Ctrl+V DETECTED at {time.time():.3f}")
                
                # Handle sequence logic
                if not paste_sequence_started:
                    current_index = 0
                    paste_sequence_started = True
                    print(f"  🆕 Starting new sequence at index {current_index}")
                else:
                    current_index = (current_index + 1) % len(history)
                    print(f"  ➡️ Advancing to index {current_index}")
                
                # Simulate copying the item to clipboard
                simulate_copy_to_clipboard(history[current_index])
                
                def do_paste():
                    global processing, v_pressed
                    print(f"  🚀 Starting paste thread")
                    time.sleep(0.03)
                    print(f"  📤 Sending simulated Ctrl+V")
                    keyboard.press_and_release('ctrl+v')
                    time.sleep(0.05)
                    processing = False
                    v_pressed = False
                    print(f"  ✅ Done processing")
                
                threading.Thread(target=do_paste, daemon=True).start()
                print(f"  ⛔ Suppressing original V key")
                return False
        else:
            v_pressed = False
    
    return True

# CRITICAL: Must set suppress=True
hook = keyboard.hook(hook_callback, suppress=True)
print("Hook installed with suppress=True")
print("Waiting for Ctrl+V... (press ESC to exit)")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
