"""
Test script to verify the root cause of the keyboard library issue:
The problem is that send() sets is_replaying=False immediately after sending,
but Windows hook callbacks are asynchronous.
"""
import keyboard
import time
import threading
from ctypes import windll

# Initialize listener first
keyboard._listener.start_if_necessary()

print("=== keyboard library is_replaying analysis ===")
print(f"Current is_replaying: {keyboard._listener.is_replaying}")

# Look at the direct_callback function
import inspect
print("\n=== direct_callback function (line 222-237) ===")
direct_source = inspect.getsource(keyboard._listener.direct_callback)
print(direct_source[:600])

print("\n=== send function (line 363-390) ===")
send_source = inspect.getsource(keyboard.send)
print(send_source[:1000])

# Test the timing issue
print("\n" + "="*60)
print("TEST 1: Verify the root cause - async callback timing")
print("="*60)

hook_calls = []

def test_hook(event):
    if event.name == 'v':
        status = "REPLAYING" if keyboard._listener.is_replaying else "NORMAL"
        hook_calls.append((time.time(), event.event_type, keyboard._listener.is_replaying))
        print(f"  HOOK: v {event.event_type} - is_replaying={keyboard._listener.is_replaying} [{status}]")
    return True

keyboard.hook(test_hook, suppress=True)
time.sleep(0.1)

# Test 1: Immediate reset (current buggy behavior)
print("\n--- Test 1a: Immediate reset (current keyboard library behavior) ---")
hook_calls.clear()

# Simulate what keyboard.send() does
keyboard._listener.is_replaying = True
print(f"  Set is_replaying=True at: {time.time() % 100:.4f}")

# Send V key
windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
windll.user32.keybd_event(0x56, 0, 2, 0)  # V up
print(f"  Sent V key at: {time.time() % 100:.4f}")

# IMMEDIATE reset - this is the BUG!
keyboard._listener.is_replaying = False
print(f"  Set is_replaying=False at: {time.time() % 100:.4f}")

time.sleep(0.1)

if hook_calls:
    print(f"\n  ✓ BUG CONFIRMED! Hook was called {len(hook_calls)} times!")
    for t, typ, repl in hook_calls:
        print(f"    - Callback at {t % 100:.4f}: v {typ}, is_replaying={repl}")
    print("  REASON: Callback arrived AFTER is_replaying was reset to False!")
else:
    print("\n  ✗ Hook was not called")

# Test 2: Delayed reset (the fix)
print("\n" + "="*60)
print("TEST 2: Delayed reset (the FIX)")
print("="*60)

hook_calls.clear()

keyboard._listener.is_replaying = True
print(f"  Set is_replaying=True at: {time.time() % 100:.4f}")

windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
windll.user32.keybd_event(0x56, 0, 2, 0)  # V up
print(f"  Sent V key at: {time.time() % 100:.4f}")

# DELAYED reset - the FIX!
def delayed_reset():
    time.sleep(0.05)  # Give Windows time to deliver callbacks
    keyboard._listener.is_replaying = False
    print(f"  Set is_replaying=False at: {time.time() % 100:.4f}")

threading.Thread(target=delayed_reset, daemon=True).start()

time.sleep(0.2)

if not hook_calls:
    print(f"\n  ✓ FIX CONFIRMED! Hook was NOT called!")
    print("  REASON: is_replaying stayed True long enough for callback to see it!")
else:
    print(f"\n  ✗ Hook was still called {len(hook_calls)} times")
    for t, typ, repl in hook_calls:
        print(f"    - Callback at {t % 100:.4f}: v {typ}, is_replaying={repl}")

# Test 3: Check LLKHF_INJECTED flag (another approach)
print("\n" + "="*60)
print("TEST 3: Check if we can detect injected keys via flags")
print("="*60)

# Let's check what flags simulated keys have
import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL('user32', use_last_error=True)

HC_ACTION = 0
LLKHF_INJECTED = 0x00000010

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = (
        ('vkCode', wintypes.DWORD),
        ('scanCode', wintypes.DWORD),
        ('flags', wintypes.DWORD),
        ('time', wintypes.DWORD),
        ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong)),
    )

LowLevelKeyboardProc = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    ctypes.c_int,
    wintypes.WPARAM,
    ctypes.POINTER(KBDLLHOOKSTRUCT),
)

hooked_events = []

def hook_proc(nCode, wParam, lParam):
    if nCode == HC_ACTION:
        kb = lParam.contents
        is_injected = (kb.flags & LLKHF_INJECTED) != 0
        if kb.vkCode == 0x56:  # V key
            hooked_events.append((time.time(), wParam, is_injected, kb.flags))
            print(f"  LL HOOK: V, injected={is_injected}, flags=0x{kb.flags:08X}")
    return user32.CallNextHookEx(None, nCode, wParam, lParam)

# Set Windows hook
hHook = user32.SetWindowsHookExW(13, LowLevelKeyboardProc(hook_proc), None, 0)
if not hHook:
    print(f"  Failed to set hook: {ctypes.GetLastError()}")

print("\n  Sending simulated V key...")
hooked_events.clear()

keyboard._listener.is_replaying = True
windll.user32.keybd_event(0x56, 0, 0, 0)  # V down
windll.user32.keybd_event(0x56, 0, 2, 0)  # V up
keyboard._listener.is_replaying = False

time.sleep(0.1)

print(f"\n  Detected {len(hooked_events)} events")
for t, wp, inj, flags in hooked_events:
    event_type = "DOWN" if wp == 0x0100 else "UP" if wp == 0x0101 else str(wp)
    print(f"    - {event_type}: injected={inj}, flags=0x{flags:08X}")

# Cleanup
user32.UnhookWindowsHookEx(hHook)
keyboard.unhook_all()

print("\n" + "="*60)
print("SUMMARY")
print("="*60)
print("""
ROOT CAUSE: keyboard.send() has a fundamental timing bug!

1. keyboard.send() does:
   a. _listener.is_replaying = True
   b. Send key via keybd_event()
   c. _listener.is_replaying = False   <<<< IMMEDIATELY!

2. Windows low-level hooks are ASYNCHRONOUS!
   - The hook callback is called AFTER keybd_event() returns
   - This can take 5-50ms depending on system load

3. Result:
   - When callback arrives, is_replaying is already FALSE!
   - direct_callback() doesn't skip the event!
   - Our hook gets simulated keys as if they were user input!
   - INFINITE LOOP!

THE FIX:
   Keep is_replaying = True until we KNOW the callback has been processed!
   Use a delay or better detection mechanism!

ALTERNATIVE: Check LLKHF_INJECTED flag in Windows low-level hook!
   Simulated keys have this flag set!
""")

# Now let's check if keyboard library has access to flags
print("\n" + "="*60)
print("Checking KeyboardEvent structure...")
print("="*60)

from keyboard._keyboard_event import KeyboardEvent
print(f"KeyboardEvent fields: {[f for f in dir(KeyboardEvent) if not f.startswith('_')]}")

# Check winkeyboard
print("\nChecking _winkeyboard.py event creation...")
import keyboard._winkeyboard as wk
print(inspect.getsource(wk.low_level_keyboard_handler)[:2000])
