import keyboard
import time
import threading

hotkey_triggered = False
hotkey_count = 0

def on_paste():
    global hotkey_triggered, hotkey_count
    if hotkey_triggered:
        print("Preventing recursive call!")
        return
    
    hotkey_count += 1
    print(f"Ctrl+V detected! Count: {hotkey_count}")
    
    # Test: suppress and resend
    hotkey_triggered = True
    
    def send_paste():
        global hotkey_triggered
        time.sleep(0.1)
        print("Re-sending Ctrl+V")
        keyboard.press_and_release('ctrl+v')
        time.sleep(0.1)
        hotkey_triggered = False
    
    threading.Thread(target=send_paste, daemon=True).start()
    return False  # suppress

print("Testing hotkey with suppress=True...")
print("Press Ctrl+C to exit")
print("Press Ctrl+V to test")

try:
    keyboard.add_hotkey("ctrl+v", on_paste, suppress=True, trigger_on_release=False)
    print("Hotkey registered!")
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nExiting...")
except Exception as e:
    print(f"Error: {e}")
