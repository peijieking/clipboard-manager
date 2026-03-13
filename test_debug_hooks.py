import keyboard
import time
import threading

# 关键发现：检查 blocking_hooks 的调用逻辑
# line 236: if not all(hook(event) for hook in self.blocking_hooks):
# 问题：如果 hook 返回 False，all() 会短路，但返回值是 False
# 所以 `not all(...)` 会变成 True，然后返回 False 来抑制按键

print("Testing the core issue!")
print("=" * 60)

# 测试 all() 函数行为
test_hooks_returns = [True, False, True]
print(f"Test all() with {test_hooks_returns}: all={all(test_hooks_returns)}, not all={not all(test_hooks_returns)}")
print()

ctrl_held = False
processing = False
v_pressed = False

# 增加一个标志来跟踪我们是否正在发送按键
_sending_simulated_keys = False
_original_send = keyboard.send

def wrapped_send(hotkey, do_press=True, do_release=True):
    """Wrapper for send to ensure is_replaying is set properly"""
    global _sending_simulated_keys
    _sending_simulated_keys = True
    keyboard._listener.is_replaying = True
    try:
        return _original_send(hotkey, do_press, do_release)
    finally:
        keyboard._listener.is_replaying = False
        _sending_simulated_keys = False

# Monkey patch
keyboard.send = wrapped_send
keyboard.press_and_release = wrapped_send

def debug_hook(event):
    global ctrl_held, processing, v_pressed
    
    # 1. 首先检查是否是模拟按键 - 这应该在最开始
    if keyboard._listener.is_replaying or _sending_simulated_keys:
        print(f"[HOOK] SIMULATED: {event.name} {event.event_type} -> ALLOW")
        return True
    
    # 2. 跟踪 Ctrl 状态
    if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
        if event.event_type == 'down':
            ctrl_held = True
        else:
            ctrl_held = False
        print(f"[HOOK] Ctrl {event.event_type} -> held={ctrl_held}")
        return True
    
    # 3. 处理 V 键
    if event.name == 'v':
        print(f"[HOOK] V {event.event_type} -> ctrl={ctrl_held}, processing={processing}")
        
        if event.event_type == 'down':
            if v_pressed:
                print(f"  -> V repeat, SUPPRESS")
                return False
            
            if ctrl_held and not processing:
                v_pressed = True
                processing = True
                print(f"  -> Ctrl+V DETECTED!")
                
                def do_paste():
                    global processing, v_pressed
                    print(f"\n  [THREAD] Starting...")
                    time.sleep(0.05)
                    
                    # 手动确保 is_replaying
                    keyboard._listener.is_replaying = True
                    print(f"  [THREAD] is_replaying set to True")
                    
                    # 发送粘贴
                    print(f"  [THREAD] Sending Ctrl+V...")
                    keyboard.press_and_release('ctrl+v')
                    
                    # 短暂延迟后再重置
                    time.sleep(0.05)
                    keyboard._listener.is_replaying = False
                    print(f"  [THREAD] is_replaying reset")
                    
                    processing = False
                    v_pressed = False
                    print(f"  [THREAD] Done\n")
                
                threading.Thread(target=do_paste, daemon=True).start()
                print(f"  -> SUPPRESS original V")
                return False
        else:
            v_pressed = False
    
    return True

# 让我们检查 blocking_hooks 的调用顺序
original_direct = keyboard._listener.direct_callback

def debug_direct(event):
    ir = keyboard._listener.is_replaying
    print(f"[DIRECT] {event.name} {event.event_type}, is_replaying={ir}")
    
    # 先检查 is_replaying
    if ir:
        print(f"  -> is_replaying=True, ALLOW")
        return True
    
    # 调用 blocking hooks
    for i, hook in enumerate(keyboard._listener.blocking_hooks):
        result = hook(event)
        print(f"  -> hook[{i}] returned {result}")
        if not result:
            print(f"  -> hook returned False, SUPPRESS EVENT")
            return False
    
    return original_direct(event)

keyboard._listener.direct_callback = debug_direct

# 安装钩子
hook = keyboard.hook(debug_hook, suppress=True)
print("Hook installed. Test in Notepad! Press ESC to exit.")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    keyboard._listener.direct_callback = original_direct
    keyboard.send = _original_send
    keyboard.press_and_release = _original_send
    print("Done!")
