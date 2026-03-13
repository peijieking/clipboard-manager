import keyboard
import time

# Test: Understanding the suppress mechanism
print("Test: Understanding keyboard.hook() suppress mechanism")
print("=" * 60)
print("Test 1: hook without suppress=True - returning False does NOT suppress")
print("Press 'a' - should print message but NOT suppress")
print("Press ESC to continue to next test\n")

def test_hook_no_suppress(event):
    if event.name == 'a' and event.event_type == 'down':
        print(f"Hook caught 'a', returning False - but WON'T suppress because suppress=False")
        return False  # This won't suppress without suppress=True
    return True

hook1 = keyboard.hook(test_hook_no_suppress, suppress=False)
keyboard.wait('esc')
keyboard.unhook(hook1)

print("\n" + "=" * 60)
print("Test 2: hook with suppress=True - returning False WILL suppress")
print("Press 'a' - should be BLOCKED")
print("Press 'b' - should pass through normally")
print("Press ESC to continue to next test\n")

def test_hook_suppress(event):
    if event.name == 'a' and event.event_type == 'down':
        print(f"Hook caught 'a', returning False - this SHOULD suppress")
        return False  # This WILL suppress when suppress=True
    elif event.name == 'b' and event.event_type == 'down':
        print(f"Hook caught 'b', returning True - should pass through")
        return True
    return True  # Allow all other keys

hook2 = keyboard.hook(test_hook_suppress, suppress=True)
keyboard.wait('esc')
keyboard.unhook(hook2)

print("\n" + "=" * 60)
print("Test 3: Ctrl+V suppression test")
print("Press Ctrl+V - should be BLOCKED and we'll simulate our own paste")
print("Press ESC to exit\n")

ctrl_held = False

def test_ctrl_v(event):
    global ctrl_held
    
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        return True  # Don't suppress Ctrl itself
    
    if event.name == 'v' and event.event_type == 'down':
        if ctrl_held:
            print("Ctrl+V detected! Suppressing original and simulating...")
            # Here we would do our custom logic
            time.sleep(0.1)
            print("Simulating our own paste action")
            # keyboard.press_and_release('ctrl+v')  # Would cause recursion!
            return False  # Suppress the original
        else:
            print("V pressed without Ctrl - passing through")
            return True
    
    return True  # Allow other keys

hook3 = keyboard.hook(test_ctrl_v, suppress=True)
keyboard.wait('esc')
keyboard.unhook(hook3)

print("\nDone!")
