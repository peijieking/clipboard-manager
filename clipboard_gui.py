import tkinter as tk
from tkinter import messagebox
import pyperclip
import time
import threading
from collections import OrderedDict
import keyboard
import re
import os
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

history = OrderedDict()
history_with_time = []
MAX_HISTORY = 100
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False
_paste_hotkey_triggered = False
_hotkey_processing = False
_pending_paste = False
HISTORY_FILE = "clipboard_history.md"
ENTRY_SEPARATOR = "=== CLIPBOARD ENTRY ==="

def get_first_line(text, max_length=80):
    """Get first non-empty line of text, truncated to max_length"""
    if not text:
        return ""
    # 跳过开头的空行，找到第一个有内容的行
    lines = text.split('\n')
    for line in lines:
        stripped = line.strip()
        if stripped:
            if len(stripped) > max_length:
                return stripped[:max_length] + "..."
            return stripped
    return ""

def load_history_from_file():
    """从文件加载剪切板历史"""
    global history_with_time, history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
                # 文件中是旧的在前，新的在后，需要反转
                temp_entries = []
                for entry in entries:
                    if entry.strip():
                        lines = entry.strip().split('\n')
                        if len(lines) >= 2:
                            time_line = lines[0].replace('**时间**: ', '').strip()
                            full_content = '\n'.join(lines[1:])
                            if full_content:
                                temp_entries.append({
                                    'content': get_first_line(full_content),
                                    'time': time_line,
                                    'full_content': full_content
                                })
                                history[full_content] = True
                # 反转使最新的在前面
                history_with_time = list(reversed(temp_entries))
            print(f"Loaded {len(history_with_time)} entries from file")
        except Exception as e:
            print(f"Error loading history: {e}")

def save_history_to_file():
    """保存剪切板历史到文件"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            # 按时间顺序保存：旧的在前，新的在后
            for idx, item in enumerate(reversed(history_with_time)):
                if idx > 0:
                    f.write(f"\n{ENTRY_SEPARATOR}\n")
                f.write(f"**时间**: {item['time']}\n")
                f.write(f"{item['full_content']}\n")
    except Exception as e:
        print(f"Error saving history: {e}")

def monitor_clipboard(tree):
    """Background thread: watches clipboard & updates GUI"""
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started, history_with_time, _pending_paste

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            # Ignore if we're in the middle of auto-paste operations
            if _clearing or _copying_back or _auto_advancing or _pending_paste:
                time.sleep(0.1)
                continue
            
            if text and text.strip():
                # Ignore echoes from auto-advance operations
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 2.0:
                    time.sleep(0.1)
                    continue
                
                # Check if this is user's new copy or just re-copying existing item
                if text in history:
                    # If re-copying existing item, move it to top
                    for i, item in enumerate(history_with_time):
                        if item['full_content'] == text:
                            if i > 0:  # Only if not already at top
                                del history_with_time[i]
                                time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(current_time))
                                history_with_time.insert(0, {
                                    'content': get_first_line(text),
                                    'full_content': text,
                                    'time': time_str
                                })
                                tree.after(0, lambda: refresh_treeview(tree))
                            break
                else:
                    # Truly new content
                    print(f"Added to history: {text[:30]}...")
                    time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(current_time))
                    history_with_time.insert(0, {
                        'content': get_first_line(text),
                        'full_content': text,
                        'time': time_str
                    })
                    history[text] = True
                    last_clipboard_change_time = current_time
                    
                    while len(history_with_time) > MAX_HISTORY:
                        removed = history_with_time.pop()
                        if removed['full_content'] in history:
                            del history[removed['full_content']]
                    
                    current_index = 0
                    _paste_sequence_started = False
                    _last_auto_advance_text = ""
                    
                    save_history_to_file()
                    
                    tree.after(0, lambda: refresh_treeview(tree))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.2)

_is_replaying_override = False
_replay_lock = threading.Lock()

def monitor_paste_events():
    """Monitor for Ctrl+V paste events using low-level hook"""
    global auto_advance_enabled, _hotkey_processing, _pending_paste, _paste_sequence_started
    global _is_replaying_override
    
    ctrl_held = False
    v_pressed = False
    
    def on_key_event(event):
        global _hotkey_processing, _pending_paste, _paste_sequence_started, _is_replaying_override
        
        # Let our own simulated keys pass through - check both flags
        if keyboard._listener.is_replaying or _is_replaying_override:
            return True
        
        # Track Ctrl key state
        if event.name in ['ctrl', 'left ctrl', 'right ctrl']:
            nonlocal ctrl_held
            if event.event_type == 'down':
                ctrl_held = True
            else:
                ctrl_held = False
                # Reset sequence when Ctrl is released
                if _paste_sequence_started:
                    _paste_sequence_started = False
            return True
        
        # Handle V key
        if event.name == 'v':
            if event.event_type == 'down':
                nonlocal v_pressed
                if v_pressed:
                    return False  # Already pressed, suppress
                
                if ctrl_held and auto_advance_enabled and history_with_time and not _hotkey_processing:
                    v_pressed = True
                    _hotkey_processing = True
                    
                    # Advance to next item (first time stays at 0)
                    advance_to_next_item()
                    
                    # Schedule the actual paste
                    def do_paste():
                        global _hotkey_processing, _pending_paste, _is_replaying_override
                        nonlocal v_pressed, ctrl_held
                        
                        time.sleep(0.03)
                        _pending_paste = True
                        
                        # CRITICAL: Set is_replaying BEFORE sending keys and KEEP it set 
                        # until we're sure all events have been processed
                        with _replay_lock:
                            _is_replaying_override = True
                            keyboard._listener.is_replaying = True
                        
                        try:
                            # Since user is holding Ctrl, we only need to send V
                            # Sending full ctrl+v would cause issues because Ctrl is already down
                            keyboard.press_and_release('v')
                        finally:
                            # Delay reset to ensure Windows hook has processed the event
                            def reset_replay():
                                global _is_replaying_override
                                time.sleep(0.1)
                                with _replay_lock:
                                    _is_replaying_override = False
                                    keyboard._listener.is_replaying = False
                            
                            threading.Thread(target=reset_replay, daemon=True).start()
                        
                        time.sleep(0.05)
                        _pending_paste = False
                        _hotkey_processing = False
                        v_pressed = False
                    
                    threading.Thread(target=do_paste, daemon=True).start()
                    return False  # SUPPRESS this key press
            else:
                v_pressed = False
        
        return True  # Allow all other keys
    
    try:
        # CRITICAL: Must use suppress=True for return False to work
        keyboard.hook(on_key_event, suppress=True)
        print("Paste monitoring enabled using keyboard hook with suppress=True!")
        return True
    except Exception as e:
        print(f"Could not monitor paste events: {e}")
        return False

def advance_to_next_item():
    """Automatically advance to the next item in history"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _last_auto_advance_text, _paste_sequence_started
    
    if not history_with_time or not auto_advance_enabled:
        return
    
    if len(history_with_time) == 0:
        return
    
    if not _paste_sequence_started:
        # 第一次粘贴：使用第一项
        current_index = 0
        _paste_sequence_started = True
    else:
        # 后续粘贴：前进到下一项
        current_index = (current_index + 1) % len(history_with_time)
    
    _auto_advancing = True
    _copying_back = True
    
    current_text = history_with_time[current_index]['full_content']
    
    last_clipboard_change_time = time.time()
    _last_auto_advance_text = current_text
    pyperclip.copy(current_text)
    
    print(f"Auto-advance: item #{current_index} - {current_text[:50]}...")
    
    def re_enable():
        global _copying_back, _auto_advancing
        time.sleep(0.3)
        _copying_back = False
        _auto_advancing = False
    
    threading.Thread(target=re_enable, daemon=True).start()

def refresh_treeview(tree, filter_text=None, use_regex=False):
    """Refresh treeview with current history"""
    for item in tree.get_children():
        tree.delete(item)
    
    items_to_show = []
    
    if filter_text and filter_text.strip():
        for original_idx, item in enumerate(history_with_time):
            content = item['full_content']
            try:
                if use_regex:
                    if re.search(filter_text, content, re.IGNORECASE):
                        items_to_show.append((original_idx, item))
                else:
                    if filter_text.lower() in content.lower():
                        items_to_show.append((original_idx, item))
            except re.error as e:
                print(f"Regex error: {e}")
    else:
        items_to_show = [(idx, item) for idx, item in enumerate(history_with_time)]
    
    for display_idx, (original_idx, item) in enumerate(items_to_show):
        tree.insert('', 'end', values=(display_idx + 1, item['content'], item['time']), iid=str(original_idx))

def toggle_auto_advance():
    """Toggle auto-advance mode"""
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    
    if auto_advance_enabled:
        print("Auto-advance enabled! First Ctrl+V will paste the newest item!")
    else:
        print("Auto-advance disabled - normal clipboard behavior")
    
    return auto_advance_enabled

def reset_to_newest(tree=None):
    """Reset to the most recent clipboard item"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history_with_time:
        current_index = 0
        _paste_sequence_started = False
        newest_item = history_with_time[current_index]['full_content']
        
        _copying_back = True
        _auto_advancing = True
        last_clipboard_change_time = time.time()
        pyperclip.copy(newest_item)
        
        print(f"Reset to newest: {newest_item[:50]}")
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()
        if tree:
            refresh_treeview(tree)

def reset_to_start_sequence(tree=None):
    """Reset to start of paste sequence (oldest item)"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history_with_time:
        current_index = len(history_with_time) - 1
        _paste_sequence_started = False
        oldest_item = history_with_time[current_index]['full_content']
        
        _copying_back = True
        _auto_advancing = True
        last_clipboard_change_time = time.time()
        pyperclip.copy(oldest_item)
        
        print(f"Reset to start of sequence: {oldest_item[:50]}")
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()
        if tree:
            refresh_treeview(tree)

def copy_selected(tree):
    """Copy selected item back to clipboard"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
    
    try:
        selection = tree.selection()
        if selection:
            idx = int(selection[0])
            if 0 <= idx < len(history_with_time):
                selected_item = history_with_time[idx]
                selected_text = selected_item['full_content']
                
                current_index = idx
                _paste_sequence_started = False
                
                _copying_back = True
                _auto_advancing = True
                last_clipboard_change_time = time.time()
                pyperclip.copy(selected_text)
                
                def re_enable():
                    global _copying_back, _auto_advancing
                    time.sleep(1.0)
                    _copying_back = False
                    _auto_advancing = False
                
                threading.Thread(target=re_enable, daemon=True).start()
                print(f"Copied: {selected_text[:50]}...")
    except Exception as e:
        print(f"Copy failed: {e}")

def clear_history(tree, detail_text):
    """Clear history + treeview"""
    global history, history_with_time, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    history_with_time.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")
    
    for item in tree.get_children():
        tree.delete(item)
    detail_text.delete('1.0', tk.END)
    
    save_history_to_file()
    time.sleep(0.6)
    _clearing = False

def on_tree_select(event, tree, detail_text):
    """Handle treeview selection to show details"""
    try:
        selection = tree.selection()
        if selection:
            idx = int(selection[0])
            if 0 <= idx < len(history_with_time):
                selected_item = history_with_time[idx]
                
                # Get display index
                display_idx = 1
                for child in tree.get_children():
                    if child == selection[0]:
                        break
                    display_idx += 1
                
                detail_text.delete('1.0', tk.END)
                
                # Add header with index and time
                header = f"{'='*60}\n"
                header += f" 序号: {display_idx}  |  时间: {selected_item['time']}\n"
                header += f"{'='*60}\n\n"
                
                detail_text.insert('1.0', header + selected_item['full_content'])
    except Exception as e:
        print(f"Selection error: {e}")

def on_double_click(event, tree):
    """Double-click to copy"""
    try:
        item = tree.identify_row(event.y)
        if item:
            tree.selection_set(item)
            copy_selected(tree)
    except Exception as e:
        print(f"Double-click failed: {e}")

def search_history(tree, search_var, use_regex_var):
    """Search history"""
    filter_text = search_var.get()
    use_regex = use_regex_var.get()
    refresh_treeview(tree, filter_text, use_regex)

def main():
    app = ttk.Window(themename="darkly")
    app.title("剪切板历史管理器")
    app.geometry("1000x700")
    
    app.attributes('-topmost', True)
    app.attributes('-alpha', 0.95)

    load_history_from_file()

    title_label = ttk.Label(app, text="剪切板历史管理器", font=("Arial", 16, "bold"))
    title_label.pack(pady=10)

    status_frame = ttk.Frame(app)
    status_frame.pack(pady=5, fill=tk.X, padx=10)
    
    status_label = ttk.Label(status_frame, text="自动粘贴: 关闭", font=("Arial", 11), 
                            bootstyle="danger")
    status_label.pack(side=tk.LEFT)

    search_frame = ttk.LabelFrame(app, text="搜索")
    search_frame.pack(fill=tk.X, padx=10, pady=5)
    
    search_inner_frame = ttk.Frame(search_frame)
    search_inner_frame.pack(fill=tk.X, padx=10, pady=10)
    
    search_var = tk.StringVar()
    search_entry = ttk.Entry(search_inner_frame, textvariable=search_var, font=("Arial", 11))
    search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    
    use_regex_var = tk.BooleanVar(value=False)
    regex_check = ttk.Checkbutton(search_inner_frame, text="正则表达式", variable=use_regex_var,
                                  bootstyle="primary-round-toggle")
    regex_check.pack(side=tk.LEFT, padx=5)
    
    search_btn = ttk.Button(search_inner_frame, text="搜索", bootstyle="primary",
                            command=lambda: search_history(tree, search_var, use_regex_var))
    search_btn.pack(side=tk.LEFT, padx=5)
    
    clear_search_btn = ttk.Button(search_inner_frame, text="清除", bootstyle="secondary",
                                  command=lambda: [search_var.set(""), refresh_treeview(tree)])
    clear_search_btn.pack(side=tk.LEFT, padx=5)

    paned_window = ttk.Panedwindow(app, orient=VERTICAL)
    paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    tree_frame = ttk.LabelFrame(app, text="剪切板历史")
    paned_window.add(tree_frame, weight=3)

    tree_inner_frame = ttk.Frame(tree_frame)
    tree_inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    columns = ('序号', '内容', '时间')
    tree = ttk.Treeview(tree_inner_frame, columns=columns, show='headings', bootstyle="info")
    
    tree.heading('序号', text='序号')
    tree.heading('内容', text='内容')
    tree.heading('时间', text='时间')
    
    tree.column('序号', width=60, anchor=tk.CENTER)
    tree.column('内容', width=600)
    tree.column('时间', width=150, anchor=tk.CENTER)
    
    scrollbar = ttk.Scrollbar(tree_inner_frame, orient=tk.VERTICAL, command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    detail_frame = ttk.LabelFrame(app, text="详细内容")
    paned_window.add(detail_frame, weight=2)

    detail_inner_frame = ttk.Frame(detail_frame)
    detail_inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    detail_text = tk.Text(detail_inner_frame, font=("Consolas", 11), wrap=tk.WORD, bg="#2b2b2b", fg="white")
    detail_scrollbar = ttk.Scrollbar(detail_inner_frame, orient=tk.VERTICAL, command=detail_text.yview)
    detail_text.configure(yscrollcommand=detail_scrollbar.set)
    
    detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    tree.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, tree, detail_text))
    tree.bind('<Double-1>', lambda e: on_double_click(e, tree))

    control_frame = ttk.Frame(app)
    control_frame.pack(pady=5)

    def toggle_button():
        enabled = toggle_auto_advance()
        if enabled:
            toggle_advance_btn.config(text="关闭自动粘贴", bootstyle="success")
            status_label.config(text="自动粘贴: 开启", bootstyle="success")
        else:
            toggle_advance_btn.config(text="开启自动粘贴", bootstyle="danger")
            status_label.config(text="自动粘贴: 关闭", bootstyle="danger")
        refresh_treeview(tree)

    toggle_advance_btn = ttk.Button(control_frame, text="开启自动粘贴", 
                                  command=toggle_button, bootstyle="danger")
    toggle_advance_btn.pack(side=tk.LEFT, padx=5)

    reset_newest_btn = ttk.Button(control_frame, text="重置到最新", 
                                 command=lambda: reset_to_newest(tree), bootstyle="warning")
    reset_newest_btn.pack(side=tk.LEFT, padx=5)

    reset_sequence_btn = ttk.Button(control_frame, text="重置到开始", 
                                  command=lambda: reset_to_start_sequence(tree), bootstyle="info")
    reset_sequence_btn.pack(side=tk.LEFT, padx=5)

    copy_btn = ttk.Button(control_frame, text="复制选中", 
                        command=lambda: copy_selected(tree), bootstyle="primary")
    copy_btn.pack(side=tk.LEFT, padx=5)

    clear_btn = ttk.Button(control_frame, text="清空历史", 
                         command=lambda: clear_history(tree, detail_text), bootstyle="danger")
    clear_btn.pack(side=tk.LEFT, padx=5)

    quit_btn = ttk.Button(control_frame, text="退出", command=app.destroy, bootstyle="secondary")
    quit_btn.pack(side=tk.LEFT, padx=5)

    instructions_frame = ttk.LabelFrame(app, text="使用说明")
    instructions_frame.pack(fill=tk.X, padx=10, pady=5)

    instructions_inner_frame = ttk.Frame(instructions_frame)
    instructions_inner_frame.pack(fill=tk.X, padx=5, pady=5)
    
    instructions = [
        "1. 复制内容会自动记录到历史中",
        "2. 点击列表项查看详细内容",
        "3. 双击列表项复制到剪贴板",
        "4. 开启自动粘贴后，按Ctrl+V会依次粘贴历史项",
        "5. 支持关键字搜索和正则表达式搜索",
        f"6. 历史自动保存到: {HISTORY_FILE}"
    ]
    
    for instruction in instructions:
        ttk.Label(instructions_inner_frame, text=instruction, font=("Arial", 9)).pack(anchor=tk.W)

    refresh_treeview(tree)

    threading.Thread(target=monitor_clipboard, args=(tree,), daemon=True).start()
    
    paste_monitoring = monitor_paste_events()

    def update_status():
        status_text = f"自动粘贴: {'开启' if auto_advance_enabled else '关闭'} | 历史数量: {len(history_with_time)}"
        status_label.config(text=status_text)
        app.after(1000, update_status)
    
    update_status()

    app.mainloop()

if __name__ == "__main__":
    main()
