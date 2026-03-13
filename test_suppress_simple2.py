import keyboard
import time

print("Simple suppress test")
print("Press 'a' - it should be SUPPRESSED")
print("Press ESC to exit")

def hook_callback(event):
    if keyboard._listener.is_replaying:
        print(f"REPLAY: {event.name} {event.event_type}")
        return True
    
    print(f"EVENT: {event.name} {event.event_type}")
    
    if event.name == 'a' and event.event_type == 'down':
        print("  -> SUPPRESSING 'a'")
        return False
    
    return True

hook = keyboard.hook(hook_callback, suppress=True)
print("Hook installed with suppress=True")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    print("\nDone!")
