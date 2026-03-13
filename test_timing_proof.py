"""
Proof of the timing issue with is_replaying
"""
import keyboard
import time
import threading
from ctypes import windll

# Store original functions
original_direct_callback = keyboard._listener.direct_callback
original_send = keyboard.send

event_timestamps = []

def patched_direct_callback(event):
    """Track when events arrive"""
    arrival_time = time.time()
    is_replaying = keyboard._listener.is_replaying
    event_timestamps.append((arrival_time, is_replaying, event))
    print(f"  [HOOK] t={arrival_time-start_time:.4f}s, is_replaying={is_replaying}, event={event}")
    return original_direct_callback(event)

keyboard._listener.direct_callback = patched_direct_callback

def patched_send(hotkey, do_press=True, do_release=True):
    """Track when send is called"""
    global send_start, send_end
    send_start = time.time()
    print(f"  [SEND] start t={send_start-start_time:.4f}s")
    
    keyboard._listener.is_replaying = True
    print(f"  [SEND] set is_replaying=True at t={time.time()-start_time:.4f}s")
    
    parsed = keyboard.parse_hotkey(hotkey)
    for step in parsed:
        if do_press:
            for scan_codes in step:
                keyboard._winkeyboard.press(scan_codes[0])
                print(f"  [SEND] pressed at t={time.time()-start_time:.4f}s")

        if do_release:
            for scan_codes in reversed(step):
                keyboard._winkeyboard.release(scan_codes[0])
                print(f"  [SEND] released at t={time.time()-start_time:.4f}s")

    send_end = time.time()
    keyboard._listener.is_replaying = False
    print(f"  [SEND] set is_replaying=False at t={send_end-start_time:.4f}s")
    
    # Check if events have arrived yet
    print(f"  [SEND] events arrived so far: {len(event_timestamps)}")

# monkey patch
keyboard.send = patched_send
keyboard.press_and_release = patched_send

# Our hook to intercept Ctrl+V
def our_hook(event):
    if event.name == 'v' and event.event_type == 'down':
        # Check if Ctrl is pressed
        if keyboard.is_pressed('ctrl'):
            print(f"\n  [OUR_HOOK] Ctrl+V detected at t={time.time()-start_time:.4f}s")
            print(f"  [OUR_HOOK] Simulating V...")
            
            # Test our override approach
            def do_simulate():
                keyboard._listener.is_replaying = True
                override_set_time = time.time()
                print(f"  [OUR_HOOK] Set override at t={override_set_time-start_time:.4f}s")
                
                try:
                    original_send('v')  # Use original send
                finally:
                    def reset():
                        time.sleep(0.1)
                        keyboard._listener.is_replaying = False
                        print(f"  [OUR_HOOK] Reset override at t={time.time()-start_time:.4f}s")
                    threading.Thread(target=reset, daemon=True).start()
            
            threading.Thread(target=do_simulate, daemon=True).start()
            return False  # Suppress
    return True

keyboard.hook(our_hook, suppress=True)

print("Test ready. Press Ctrl+V to trigger the test.")
print("Press ESC to exit.")
print("="*60)
start_time = time.time()

def analyze():
    print("\n" + "="*60)
    print("ANALYSIS:")
    print("="*60)
    for i, (t, is_replaying, event) in enumerate(event_timestamps):
        rel_send = t - send_end if 'send_end' in locals() else -1
        print(f"  Event {i}: t={t-start_time:.4f}s, after_send={rel_send:.4f}s, is_replaying={is_replaying}, event={event}")

keyboard.wait('esc')
analyze()
