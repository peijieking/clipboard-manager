import keyboard
import time

print("TEST: What happens when we suppress V and send a new V?")
print("=" * 80)

# 这个测试将揭示核心问题：
# 当用户按住 Ctrl 并按下 V 时
# 我们抑制 V，然后发送一个模拟的 V
# 但 Ctrl 仍然是按下的！

event_log = []

def debug_hook(event):
    ir = keyboard._listener.is_replaying
    t = time.time()
    
    # 只记录 Ctrl 和 V 事件
    if event.name in ['v', 'ctrl', 'left ctrl', 'right ctrl']:
        event_log.append((t, event.name, event.event_type, ir))
        
        # 检查 Ctrl 是否被按下
        ctrl_pressed = keyboard.is_pressed('ctrl')
        print(f"[{t:.4f}] {event.name:10} {event.event_type:5}, ir={ir}, ctrl_held={ctrl_pressed}")
    
    # is_replaying 检查 - 让模拟键通过
    if ir:
        return True
    
    # 检查 Ctrl+V
    if event.name == 'v' and event.event_type == 'down':
        if keyboard.is_pressed('ctrl'):
            print(f"\n>>> Ctrl+V detected! Returning False to suppress...")
            
            # 立即发送模拟的 V
            # 注意：Ctrl 仍然被用户按住！
            print(f">>> Sending simulated 'v' (not ctrl+v)...")
            
            # 关键：确保 is_replaying 在事件处理期间保持 True
            keyboard._listener.is_replaying = True
            
            # 只发送 V，因为 Ctrl 已经按下了
            keyboard.press_and_release('v')
            
            # 问题：如果我们在这里立即设置回 False 会怎样？
            # keyboard._listener.is_replaying = False
            
            # 解决方案：延迟重置
            def reset_ir():
                time.sleep(0.05)
                keyboard._listener.is_replaying = False
                print(f">>> is_replaying reset to False after delay")
            
            import threading
            threading.Thread(target=reset_ir, daemon=True).start()
            
            return False  # 抑制原按键
    
    return True

hook = keyboard.hook(debug_hook, suppress=True)

print("\nReady! Open Notepad and press Ctrl+V")
print("Press ESC to exit...")

try:
    keyboard.wait('esc')
finally:
    keyboard.unhook(hook)
    
    print("\n\n" + "="*80)
    print("EVENT LOG:")
    print("="*80)
    for t, name, typ, ir in event_log:
        print(f"{t:.4f}: {name} {typ}, ir={ir}")
