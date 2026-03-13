import keyboard
import time
import threading

def test_suppress():
    """Test if key suppression works"""
    print("Testing suppress mechanism...")
    print("Try pressing 'a' - it should be suppressed")
    print("Press ESC to exit")
    
    def on_key(event):
        if event.name == 'esc':
            print("Exiting...")
            return True
        if event.name == 'a' and event.event_type == 'down':
            print(f"Suppressed 'a' key - event: {event}")
            return False  # Suppress
        print(f"Passing through: {event.name} {event.event_type}")
        return True
    
    keyboard.hook(on_key, suppress=True)
    
    try:
        keyboard.wait('esc')
    except:
        pass
    
    keyboard.unhook_all()

if __name__ == '__main__':
    test_suppress()
