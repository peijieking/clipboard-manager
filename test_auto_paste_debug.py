import keyboard
import time
import threading

def test_auto_paste():
    """Test the auto-paste mechanism"""
    print("Testing auto-paste mechanism...")
    print("Enable auto-paste by pressing F1")
    print("Try Ctrl+V - it should paste a custom text")
    print("Press ESC to exit")
    
    auto_advance_enabled = False
    _hotkey_processing = False
    _paste_sequence_started = False
    history = ["FIRST_ITEM (newest)", "SECOND_ITEM", "THIRD_ITEM (oldest)"]
    current_index = 0
    
    def advance_to_next_item():
        nonlocal current_index, _paste_sequence_started
        if not _paste_sequence_started:
            current_index = 0
            _paste_sequence_started = True
        else:
            current_index = (current_index + 1) % len(history)
        print(f"Selected: {history[current_index]}")
    
    def on_key_event(event):
        nonlocal _hotkey_processing, _paste_sequence_started
        
        # Check if this is our own simulated key
        if keyboard._listener.is_replaying:
            print(f"  -> is_replaying=True, passing through {event.name} {event.event_type}")
            return True
        
        # Track Ctrl key
        ctrl_held = keyboard.is_pressed('ctrl')
        
        if event.name == 'f1' and event.event_type == 'down':
            nonlocal auto_advance_enabled
            auto_advance_enabled = not auto_advance_enabled
            print(f"\nAuto-advance: {auto_advance_enabled}")
            _paste_sequence_started = False
            return True
        
        if event.name == 'esc' and event.event_type == 'down':
            print("Exiting...")
            return True
        
        if event.name == 'v' and event.event_type == 'down':
            if ctrl_held and auto_advance_enabled and not _hotkey_processing:
                print(f"\n=== Ctrl+V detected! ===")
                _hotkey_processing = True
                
                advance_to_next_item()
                
                def do_paste():
                    nonlocal _hotkey_processing
                    time.sleep(0.03)
                    print(f"  Sending Ctrl+V (is_replaying should be True)")
                    # Check is_replaying manually
                    keyboard._listener.is_replaying = True
                    keyboard.press_and_release('ctrl+v')
                    keyboard._listener.is_replaying = False
                    time.sleep(0.05)
                    _hotkey_processing = False
                    print(f"  Paste completed")
                
                threading.Thread(target=do_paste, daemon=True).start()
                print(f"  -> Returning False to suppress V")
                return False
        
        return True
    
    keyboard.hook(on_key_event, suppress=True)
    print("Hook installed with suppress=True")
    
    try:
        keyboard.wait('esc')
    except:
        pass
    
    keyboard.unhook_all()

if __name__ == '__main__':
    test_auto_paste()
