"""
Ultimate fix test for the keyboard hook recursion issue

The root cause:
1. keyboard.send() sets is_replaying=True BEFORE sending keys
2. But it sets is_replaying=False IMMEDIATELY after sending
3. Windows hooks are ASYNCHRONOUS - the event arrives later
4. When the event arrives, is_replaying is already False!

The solution:
- Keep is_replaying=True until we are SURE the event has been processed
- Use a flag that persists long enough for events to be handled
"""
import keyboard
import time
import threading

# ==============================================
# The Fix Mechanism
# ==============================================
_suppress_own_keys = False
_suppress_lock = threading.Lock()
_event_processing_delay = 0.15  # 150ms should be more than enough

def patch_direct_callback():
    """Patch the direct_callback to also check our suppress flag"""
    original_callback = keyboard._listener.direct_callback
    
    def patched_callback(event):
        # Check both flags - if either is True, let the event through
        if keyboard._listener.is_replaying or _suppress_own_keys:
            # print(f"  [PASS] Our own event: {event}")
            return True
        return original_callback(event)
    
    keyboard._listener.direct_callback = patched_callback
    print("Patched direct_callback")

# Patch send function to use our mechanism
original_send = keyboard.send

def safe_send(hotkey, do_press=True, do_release=True):
    """A safe version of send that ensures our keys are not hooked"""
    global _suppress_own_keys
    
    with _suppress_lock:
        _suppress_own_keys = True
        keyboard._listener.is_replaying = True
    
    try:
        # Parse and send without touching is_replaying
        parsed = keyboard.parse_hotkey(hotkey)
        for step in parsed:
            if do_press:
                for scan_codes in step:
                    keyboard._winkeyboard.press(scan_codes[0])
            if do_release:
                for scan_codes in reversed(step):
                    keyboard._winkeyboard.release(scan_codes[0])
    finally:
        # DELAYED reset - this is the KEY fix!
        def reset_flags():
            time.sleep(_event_processing_delay)
            with _suppress_lock:
                global _suppress_own_keys
                _suppress_own_keys = False
                keyboard._listener.is_replaying = False
            # print(f"  [RESET] Flags reset after {_event_processing_delay}s")
        
        threading.Thread(target=reset_flags, daemon=True).start()

# ==============================================
# Test Logic
# ==============================================
_ctrl_held = False
_hook_count = 0

def test_hook(event):
    global _hook_count
    _hook_count += 1
    
    # Track Ctrl state
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        global _ctrl_held
        if event.event_type == 'down':
            _ctrl_held = True
        else:
            _ctrl_held = False
        return True
    
    # Detect Ctrl+V
    if event.name == 'v' and event.event_type == 'down':
        if _ctrl_held:
            print(f"\n[HOOK] Ctrl+V detected! Hook count: {_hook_count}")
            print(f"  is_replaying={keyboard._listener.is_replaying}, _suppress_own_keys={_suppress_own_keys}")
            
            def do_paste():
                print("  [SIMULATE] Sending V...")
                safe_send('v')
                print("  [SIMULATE] Send complete")
            
            threading.Thread(target=do_paste, daemon=True).start()
            return False  # SUPPRESS!
    
    # This should NOT be called for our simulated keys
    print(f"  [SEEN] {event}")
    return True

# ==============================================
# Run Test
# ==============================================
if __name__ == "__main__":
    patch_direct_callback()
    keyboard.hook(test_hook, suppress=True)
    
    print("="*60)
    print("Ultimate Fix Test")
    print("="*60)
    print("Open Notepad and press Ctrl+V")
    print("You should see:")
    print("  - Ctrl+V is suppressed")
    print("  - Only one V is pasted (not recursive!)")
    print("Press ESC to exit")
    print("="*60)
    
    keyboard.wait('esc')
    print(f"\nTest complete. Total hooks: {_hook_count}")
