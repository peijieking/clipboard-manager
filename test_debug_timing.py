import keyboard
import time
import threading

print("Testing timing and is_replaying behavior!")
print("=" * 60)

original_direct_callback = keyboard._listener.direct_callback
original_is_replaying = keyboard._listener.is_replaying

def debug_direct_callback(event):
    print(f"  [DIRECT] event={event.name} {event.event_type}, is_replaying={keyboard._listener.is_replaying}")
    result = original_direct_callback(event)
    print(f"  [DIRECT] result={result}")
    return result

# keyboard._listener.direct_callback = debug_direct_callback

ctrl_held = False
processing = False
hook_call_count = 0

def hook_callback(event):
    global ctrl_held, processing, hook_call_count
    
    # Check is_replaying
    ir = keyboard._listener.is_replaying
    print(f"[HOOK] t={time.time():.4f}, event={event.name} {event.event_type}, is_replaying={ir}, processing={processing}")
    
    if ir:
        print(f"  -> Letting simulated key pass")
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
        hook_call_count += 1
        print(f"  -> Ctrl+V DETECTED! call_count={hook_call_count}")
        
        if processing:
            print(f"  -> BUSY - suppressing!")
            return False
        
        processing = True
        
        def do_auto_paste():
            global processing
            print(f"  [THREAD] Starting at t={time.time():.4f}")
            
            # Simulate advance
            time.sleep(0.02)
            
            print(f"  [THREAD] About to send Ctrl+V, is_replaying BEFORE send: {keyboard._listener.is_replaying}")
            
            # Check what send does internally
            keyboard._listener.is_replaying = True
            print(f"  [THREAD] is_replaying set to True manually")
            
            # Now send the keys
            print(f"  [THREAD] Sending Ctrl+V...")
            keyboard.press('ctrl')
            time.sleep(0.005)
            keyboard.press('v')
            time.sleep(0.005)
            keyboard.release('v')
            time.sleep(0.005)
            keyboard.release('ctrl')
            
            keyboard._listener.is_replaying = False
            print(f"  [THREAD] is_replaying set back to False")
            
            time.sleep(0.1)
            processing = False
            print(f"  [THREAD] Done, processing=False")
        
        threading.Thread(target=do_auto_paste, daemon=True).start()
        print(f"  -> Returning False to suppress original V")
        return False
    
    return True

# Install hook with suppress=True
hook = keyboard.hook(hook_callback, suppress=True)
print("Hook installed. Press Ctrl+V to test, ESC to exit...")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
