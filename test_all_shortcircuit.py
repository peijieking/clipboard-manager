import keyboard
import time
import threading

def hook1(event):
    print(f"hook1: {event.name} {event.event_type}")
    return True

def hook2(event):
    print(f"hook2: {event.name} {event.event_type}")
    if event.name == 'f12' and event.event_type == 'down':
        print("hook2 returning False!")
        return False
    return True

def hook3(event):
    print(f"hook3: {event.name} {event.event_type}")
    return True

# 按顺序添加hook
keyboard.hook(hook1, suppress=True)
keyboard.hook(hook2, suppress=True)
keyboard.hook(hook3, suppress=True)

print(f"blocking_hooks: {keyboard._listener.blocking_hooks}")
print(f"hook1 in blocking_hooks: {hook1 in keyboard._listener.blocking_hooks}")
print(f"hook2 in blocking_hooks: {hook2 in keyboard._listener.blocking_hooks}")
print(f"hook3 in blocking_hooks: {hook3 in keyboard._listener.blocking_hooks}")

# 测试all()的短路
def test_all():
    def a():
        print("a called")
        return True
    def b():
        print("b called")
        return False
    def c():
        print("c called")
        return True
    
    print("\nTesting all() with [a(), b(), c()]:")
    result = all(x() for x in [a, b, c])
    print(f"Result: {result}")
    print("Note: c() was NOT called because of short-circuit!")

test_all()

print("\n按 F12 测试hook顺序，按 Ctrl+C 退出")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("退出")
