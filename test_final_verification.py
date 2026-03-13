"""
Final verification test for the clipboard manager fix
"""
import keyboard
import time
import threading

_is_replaying_override = False
_replay_lock = threading.Lock()
_hotkey_processing = False
_paste_sequence_started = False
_ctrl_held = False
_v_pressed = False

def test_suppress_mechanism():
    """Test that the suppress mechanism works correctly"""
    
    def on_key_event(event):
        global _hotkey_processing, _ctrl_held, _v_pressed
        
        # Let our own simulated keys pass through
        if keyboard._listener.is_replaying or _is_replaying_override:
            print(f"  [PASS] Letting our own key through: {event.name} {event.event_type}")
            return True
        
        # Track Ctrl
        if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
            if event.event_type == 'down':
                _ctrl_held = True
            else:
                _ctrl_held = False
            return True
        
        # Track V
        if event.name == 'v':
            if event.event_type == 'down':
                if _ctrl_held and not _hotkey_processing:
                    print(f"  [INFO] Ctrl+V detected! Suppressing...")
                    _hotkey_processing = True
                    _v_pressed = True
                    
                    def do_simulate():
                        global _is_replaying_override, _hotkey_processing, _v_pressed
                        
                        with _replay_lock:
                            _is_replaying_override = True
                            keyboard._listener.is_replaying = True
                        
                        try:
                            print(f"  [INFO] Simulating V press...")
                            keyboard.press_and_release('v')
                        finally:
                            def reset():
                                global _is_replaying_override
                                time.sleep(0.15)
                                with _replay_lock:
                                    _is_replaying_override = False
                                    keyboard._listener.is_replaying = False
                                print(f"  [INFO] Reset replay flags")
                            threading.Thread(target=reset, daemon=True).start()
                        
                        time.sleep(0.1)
                        _hotkey_processing = False
                        _v_pressed = False
                    
                    threading.Thread(target=do_simulate, daemon=True).start()
                    return False  # SUPPRESS!
            else:
                _v_pressed = False
        
        return True
    
    # Install hook with suppress=True
    keyboard.hook(on_key_event, suppress=True)
    print("Hook installed with suppress=True")
    print("Press Ctrl+V to test (try in Notepad)...")
    print("Press ESC to exit...")
    
    keyboard.wait('esc')
    print("\nTest complete!")

if __name__ == "__main__":
    test_suppress_mechanism()
