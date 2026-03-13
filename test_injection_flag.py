import keyboard
import time
import threading
import ctypes

# 检查 injected 标志位
LLKHF_INJECTED = 0x00000010

def get_injected_flag():
    """检查Windows键盘事件的injected标志"""
    # 这需要在钩子回调中检查
    pass

# 尝试使用Windows API来设置is_replaying的时机
original_send = keyboard.send

def patched_send(hotkey, do_press=True, do_release=True):
    """我们自己的send版本，保持is_replaying直到事件处理完成"""
    listener = keyboard._listener
    listener.is_replaying = True
    
    try:
        parsed = keyboard.parse_hotkey(hotkey)
        for step in parsed:
            if do_press:
                for scan_codes in step:
                    keyboard._os_keyboard.press(scan_codes[0])
            if do_release:
                for scan_codes in reversed(step):
                    keyboard._os_keyboard.release(scan_codes[0])
    finally:
        # 不要立即重置，让Windows有时间处理事件
        def reset():
            time.sleep(0.05)
            listener.is_replaying = False
        threading.Thread(target=reset, daemon=True).start()

# 测试方案2：使用Windows钩子的 injected 标志
# 让我们查看Windows事件中的flags
original_process_key = None

try:
    import keyboard._winkeyboard as winkey
    original_low_level_handler = winkey.low_level_keyboard_handler
    
    def patched_low_level_handler(nCode, wParam, lParam):
        if nCode >= 0:
            vk = lParam.contents.vk_code
            flags = lParam.contents.flags
            injected = (flags & LLKHF_INJECTED) != 0
            event_type = winkey.keyboard_event_types[wParam]
            
            # 如果是注入的事件，直接放行
            if injected:
                print(f"[INJECTED] vk={vk} type={event_type} flags={flags}")
                return winkey.CallNextHookEx(None, nCode, wParam, lParam)
        
        return original_low_level_handler(nCode, wParam, lParam)
    
    print("注意：Windows钩子层面的修改需要重新初始化")
except Exception as e:
    print(f"不能修改Windows钩子: {e}")

# 测试我们的override标志方法
is_replaying_override = False
replay_lock = threading.Lock()

def test_hook(event):
    global is_replaying_override
    
    # 检查：先看listener的，再看我们的override
    if keyboard._listener.is_replaying or is_replaying_override:
        print(f"[PASS] {event.name} {event.event_type}")
        return True
    
    print(f"[CAPTURE] {event.name} {event.event_type}")
    
    if event.name == 'f10' and event.event_type == 'down':
        def do_test():
            global is_replaying_override
            
            print("\n=== 测试开始 ===")
            
            # 方案：在发送前设置两个标志
            with replay_lock:
                is_replaying_override = True
                keyboard._listener.is_replaying = True
            
            try:
                print(f"设置标志: is_replaying={keyboard._listener.is_replaying} override={is_replaying_override}")
                
                # 直接调用底层发送
                scan_code = list(keyboard._winkeyboard.from_name['a'])[0][0]
                print(f"发送 'a' scan_code={scan_code}")
                keyboard._os_keyboard.press(scan_code)
                keyboard._os_keyboard.release(scan_code)
                print(f"发送完成: is_replaying={keyboard._listener.is_replaying} override={is_replaying_override}")
                
            finally:
                def reset():
                    global is_replaying_override
                    time.sleep(0.1)
                    with replay_lock:
                        is_replaying_override = False
                        keyboard._listener.is_replaying = False
                    print(f"重置标志: is_replaying={keyboard._listener.is_replaying} override={is_replaying_override}")
                
                threading.Thread(target=reset, daemon=True).start()
        
        threading.Thread(target=do_test, daemon=True).start()
        return False
    
    return True

keyboard.hook(test_hook, suppress=True)
print("按 F10 测试，按 Ctrl+C 退出")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("退出")
