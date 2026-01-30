import tkinter as tk
from tkinter import ttk
import pyperclip
import time
import threading
from collections import OrderedDict
import keyboard
import re
import os
from datetime import datetime
import json
try:
    import ttkbootstrap as ttkb
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False
    print("ttkbootstrap not available, using standard ttk")

# Use OrderedDict to maintain order + uniqueness
history = OrderedDict()
MAX_HISTORY = 100  # Increased for better history tracking
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False  # New flag to prevent monitor interference during auto-advance
_last_auto_advance_text = ""  # Track what was last set by auto-advance
_paste_sequence_started = False  # Track if we're in an active paste sequence

# File for persistent storage
HISTORY_FILE = "clipboard_history.md"

def save_history_to_file():
    """Save clipboard history to markdown file"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("# 剪切板历史记录\n\n")
            f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            items_list = list(history.keys())
            for i, item in enumerate(reversed(items_list), 1):
                timestamp = history[item].get('timestamp', 'Unknown')
                f.write(f"## {i}. {timestamp}\n\n")
                f.write(f"```\n{item}\n```\n\n")
                f.write("---\n\n")
    except Exception as e:
        print(f"保存历史记录失败: {e}")

def load_history_from_file():
    """Load clipboard history from markdown file if it exists"""
    global history
    if not os.path.exists(HISTORY_FILE):
        return
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Simple parsing - extract content from code blocks
        code_blocks = re.findall(r'```(?:\n)?(.*?)```', content, re.DOTALL)
        timestamps = re.findall(r'## \d+\. (.*?)\n\n', content)
        
        # Load the most recent items (up to MAX_HISTORY)
        for i, (content, timestamp) in enumerate(zip(reversed(code_blocks), reversed(timestamps))):
            if i >= MAX_HISTORY:
                break
            history[content] = {'timestamp': timestamp}
            
        print(f"从文件加载了 {len(history)} 条历史记录")
    except Exception as e:
        print(f"加载历史记录失败: {e}")

def monitor_clipboard(treeview):
    """Background thread: watches clipboard & updates GUI"""
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started
    
    # Track the last clipboard content to avoid processing the same content multiple times
    last_clipboard_content = ""
    
    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            # Only process if clipboard content has actually changed
            if text != last_clipboard_content and text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                # Update the last clipboard content
                last_clipboard_content = text
                
                # Check if this is the same text we just set via auto-advance
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    print(f"Ignoring auto-advance echo: {text[:30]}...")
                    continue
                
                # Check if this might be a paste of existing history item
                if (auto_advance_enabled and 
                    text in history and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                # If item already exists and this isn't a recent paste, move it to end
                if text in history:
                    # Get the original timestamp before deleting
                    original_timestamp = history[text].get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                    del history[text]
                    # Re-add with the original timestamp
                    history[text] = {'timestamp': original_timestamp}
                else:
                    print(f"Added to history: {text[:30]}...")
                    # Add to end (most recent) with timestamp
                    history[text] = {'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                last_clipboard_change_time = current_time
                
                # Keep size limited
                while len(history) > MAX_HISTORY:
                    history.popitem(last=False)
                
                # Reset to start of sequence for next paste session
                current_index = 0  # Start from the oldest item
                _paste_sequence_started = False  # Reset paste sequence
                
                # Clear the auto-advance tracking since this is a new item
                _last_auto_advance_text = ""
                
                # Save to file and refresh GUI
                save_history_to_file()
                treeview.after(0, lambda: refresh_treeview(treeview))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    """Monitor for Ctrl+V paste events"""
    global auto_advance_enabled
    
    def on_paste():
        if auto_advance_enabled and history:
            # Advance to next item FIRST, then let the normal paste happen
            advance_to_next_item()
            # Small delay to ensure clipboard is updated before paste
            return  # Let the normal Ctrl+V proceed with our updated clipboard
    
    try:
        # Use suppress=False so the normal Ctrl+V still works after we update clipboard
        keyboard.add_hotkey("ctrl+v", on_paste, suppress=False)
        print("Paste monitoring enabled - Ctrl+V will auto-advance!")
        return True
    except Exception as e:
        print(f"Could not monitor paste events: {e}")
        return False

def advance_to_next_item():
    """Automatically advance to the next item in history"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _last_auto_advance_text, _paste_sequence_started
    
    if not history or not auto_advance_enabled:
        return
    
    items_list = list(history.keys())
    if len(items_list) == 0:
        return
    
    # Move to next item BEFORE setting clipboard
    if not _paste_sequence_started:
        # First paste: start at index 0 (oldest item)
        current_index = 0
        _paste_sequence_started = True
    else:
        # Subsequent pastes: move to next item
        current_index = (current_index + 1) % len(items_list)
    
    # Set flags to prevent monitor interference
    _auto_advancing = True
    _copying_back = True
    
    current_text = items_list[current_index]
    
    # Update clipboard with current item
    last_clipboard_change_time = time.time()
    _last_auto_advance_text = current_text
    pyperclip.copy(current_text)
    
    # Re-enable monitoring after delay
    def re_enable():
        global _copying_back, _auto_advancing
        time.sleep(1.2)  # Longer delay to ensure paste completes
        _copying_back = False
        _auto_advancing = False
    
    threading.Thread(target=re_enable, daemon=True).start()

def refresh_treeview(treeview):
    """Refresh entire treeview with current history"""
    # Clear existing items
    for item in treeview.get_children():
        treeview.delete(item)
    
    items_list = list(history.keys())
    
    if not items_list:
        return
    
    # Show most recent first in display, but track actual order
    for i, item in enumerate(reversed(items_list)):
        timestamp = history[item].get('timestamp', 'Unknown')
        display_content = item[:50] + ("..." if len(item) > 50 else "")
        
        # Highlight current active item (convert current_index to display order)
        actual_item_index = len(items_list) - 1 - i  # Convert display index to actual index
        if actual_item_index == current_index:
            display_content = f"-> {display_content}"
            tags = ('active',)
        else:
            tags = ()
        
        # Insert into treeview with serial number, content, and timestamp
        treeview.insert('', 'end', values=(i+1, display_content, timestamp), tags=tags)
    
    # Configure tag for active item
    treeview.tag_configure('active', background='lightblue')

def on_treeview_select(event, treeview, detail_text):
    """Handle treeview selection to show details"""
    selection = treeview.selection()
    if not selection:
        return
    
    # Get the selected item
    item = treeview.item(selection[0])
    values = item['values']
    
    if not values:
        return
    
    # Get the serial number to find the actual content
    serial_num = values[0]
    items_list = list(reversed(list(history.keys())))
    
    if 0 < serial_num <= len(items_list):
        actual_content = items_list[serial_num - 1]
        timestamp = history[actual_content].get('timestamp', 'Unknown')
        
        # Display full details
        detail_text.delete(1.0, tk.END)
        detail_text.insert(tk.END, f"序号: {serial_num}\n")
        detail_text.insert(tk.END, f"时间: {timestamp}\n")
        detail_text.insert(tk.END, f"内容长度: {len(actual_content)} 字符\n")
        detail_text.insert(tk.END, "-" * 40 + "\n")
        detail_text.insert(tk.END, actual_content)

def toggle_auto_advance():
    """Toggle auto-advance mode"""
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False  # Reset paste sequence when toggling
    
    if auto_advance_enabled:
        print("Auto-advance enabled! Each Ctrl+V will move to the next item automatically!")
        print("   Sequence: Copy 1,2,3,4 -> Paste 1 -> Paste 2 -> Paste 3 -> Paste 4 -> Paste 1...")
    else:
        print("Auto-advance disabled - normal clipboard behavior")
    
    return auto_advance_enabled

def reset_to_newest(treeview):
    """Reset to the most recent clipboard item"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = len(history) - 1
        _paste_sequence_started = False  # Reset paste sequence
        items_list = list(history.keys())
        newest_item = items_list[current_index]
        
        _copying_back = True
        _auto_advancing = True  # Prevent monitor interference
        last_clipboard_change_time = time.time()
        pyperclip.copy(newest_item)
        
        print(f"Reset to newest: {newest_item[:50]}")
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()
        treeview.after(100, lambda: refresh_treeview(treeview))

def reset_to_start_sequence(treeview):
    """Reset to start of paste sequence (oldest item)"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = 0  # Start from oldest
        _paste_sequence_started = False  # Reset paste sequence
        items_list = list(history.keys())
        oldest_item = items_list[current_index]
        
        _copying_back = True
        _auto_advancing = True  # Prevent monitor interference
        last_clipboard_change_time = time.time()
        pyperclip.copy(oldest_item)
        
        print(f"Reset to start of sequence: {oldest_item[:50]}")
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()
        treeview.after(100, lambda: refresh_treeview(treeview))

def copy_selected(treeview):
    """Copy selected item back to clipboard"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
    
    try:
        selection = treeview.selection()
        if selection:
            item = treeview.item(selection[0])
            values = item['values']
            
            if values:
                # Get the serial number to find the actual content
                serial_num = values[0]
                items_list = list(reversed(list(history.keys())))
                
                if 0 < serial_num <= len(items_list):
                    selected_text = items_list[serial_num - 1]
                    
                    # Update current index to match selection (convert from display order to actual order)
                    actual_index = len(history) - serial_num
                    current_index = actual_index
                    _paste_sequence_started = False  # Reset paste sequence
                    
                    _copying_back = True
                    _auto_advancing = True  # Prevent monitor interference
                    last_clipboard_change_time = time.time()
                    pyperclip.copy(selected_text)
                    
                    def re_enable():
                        global _copying_back, _auto_advancing
                        time.sleep(1.0)
                        _copying_back = False
                        _auto_advancing = False
                    
                    threading.Thread(target=re_enable, daemon=True).start()
                    treeview.after(100, lambda: refresh_treeview(treeview))
            
    except Exception as e:
        print(f"Copy failed: {e}")

def clear_history(treeview):
    """Clear history + treeview"""
    global history, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")
    
    # Clear treeview
    for item in treeview.get_children():
        treeview.delete(item)
    
    # Clear detail text
    save_history_to_file()  # Save empty history
    time.sleep(0.6)
    _clearing = False

def search_history(treeview, search_var, detail_text, regex_mode_var):
    """Search history based on keyword or regex"""
    search_term = search_var.get().strip()
    if not search_term:
        refresh_treeview(treeview)
        return
    
    # Clear existing items
    for item in treeview.get_children():
        treeview.delete(item)
    
    items_list = list(reversed(list(history.keys())))
    match_count = 0
    matched_items = []  # Store matched items with their original indices
    
    # Determine if we're using regex mode
    is_regex = regex_mode_var.get()
    
    if is_regex:
        try:
            # Compile regex pattern
            pattern = re.compile(search_term, re.IGNORECASE)
        except re.error as e:
            # If regex is invalid, show error and return
            detail_text.delete(1.0, tk.END)
            detail_text.insert(tk.END, f"正则表达式错误: {e}\n")
            detail_text.insert(tk.END, "请检查您的正则表达式语法")
            return
    
    # Search through all items
    for i, item in enumerate(items_list):
        timestamp = history[item].get('timestamp', 'Unknown')
        
        # Check if item matches search
        if is_regex:
            match = pattern.search(item)
        else:
            match = search_term.lower() in item.lower()
        
        if match:
            match_count += 1
            # Store the matched item with its original display index
            original_index = len(items_list) - i  # Original serial number
            matched_items.append((original_index, item, timestamp))
    
    # Display matched items with sequential numbering
    for serial_num, item, timestamp in matched_items:
        display_content = item[:50] + ("..." if len(item) > 50 else "")
        
        # Highlight current active item
        actual_item_index = len(history) - serial_num
        if actual_item_index == current_index:
            display_content = f"-> {display_content}"
            tags = ('active',)
        else:
            tags = ()
        
        # Insert matching item with new sequential serial number
        treeview.insert('', 'end', values=(serial_num, display_content, timestamp), tags=tags)
    
    # Configure tag for active item
    treeview.tag_configure('active', background='lightblue')
    
    # Update detail text with search results
    detail_text.delete(1.0, tk.END)
    if match_count > 0:
        search_type = "正则表达式" if is_regex else "关键字"
        detail_text.insert(tk.END, f"搜索完成: 找到 {match_count} 条匹配 '{search_term}' 的记录 (搜索类型: {search_type})\n")
        detail_text.insert(tk.END, "点击条目查看详细信息")
    else:
        detail_text.insert(tk.END, f"未找到匹配 '{search_term}' 的记录")

def main():
    # Initialize root with ttkbootstrap if available
    if TTKBOOTSTRAP_AVAILABLE:
        root = ttkb.Window(themename="superhero")  # Use a modern dark theme
    else:
        root = tk.Tk()
    
    root.title("增强版剪切板历史管理工具")
    root.geometry("900x600")
    
    root.attributes('-topmost', True)
    root.attributes('-alpha', 0.95)

    # Create style for ttk widgets
    if TTKBOOTSTRAP_AVAILABLE:
        # ttkbootstrap already provides styling
        pass
    else:
        style = ttk.Style()
        style.theme_use('clam')  # Use a modern theme
    
    # Title
    if TTKBOOTSTRAP_AVAILABLE:
        title_frame = ttkb.Frame(root)
    else:
        title_frame = ttk.Frame(root)
    title_frame.pack(pady=10)
    
    if TTKBOOTSTRAP_AVAILABLE:
        title_label = ttkb.Label(title_frame, text="增强版剪切板历史管理工具", 
                               font=("Arial", 16, "bold"), bootstyle="inverse-primary")
    else:
        title_label = ttk.Label(title_frame, text="增强版剪切板历史管理工具", 
                               font=("Arial", 16, "bold"))
    title_label.pack()

    # Status frame
    if TTKBOOTSTRAP_AVAILABLE:
        status_frame = ttkb.Frame(root)
    else:
        status_frame = ttk.Frame(root)
    status_frame.pack(pady=5)
    
    if TTKBOOTSTRAP_AVAILABLE:
        status_label = ttkb.Label(status_frame, text="自动前进: 关闭", 
                                 font=("Arial", 11), bootstyle="danger")
    else:
        status_label = ttk.Label(status_frame, text="自动前进: 关闭", 
                                font=("Arial", 11), foreground="red")
    status_label.pack()

    def update_status():
        status_text = "自动前进: 开启" if auto_advance_enabled else "自动前进: 关闭"
        if TTKBOOTSTRAP_AVAILABLE:
            status_color = "success" if auto_advance_enabled else "danger"
            status_label.config(text=status_text, bootstyle=status_color)
        else:
            status_color = "green" if auto_advance_enabled else "red"
            status_label.config(text=status_text, foreground=status_color)
        root.after(1000, update_status)  # Update every second
    
    update_status()

    # Search frame
    if TTKBOOTSTRAP_AVAILABLE:
        search_frame = ttkb.Frame(root)
    else:
        search_frame = ttk.Frame(root)
    search_frame.pack(fill=tk.X, padx=10, pady=5)
    
    if TTKBOOTSTRAP_AVAILABLE:
        ttkb.Label(search_frame, text="搜索:").pack(side=tk.LEFT, padx=5)
    else:
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT, padx=5)
    
    search_var = tk.StringVar()
    if TTKBOOTSTRAP_AVAILABLE:
        search_entry = ttkb.Entry(search_frame, textvariable=search_var, width=30)
    else:
        search_entry = ttk.Entry(search_frame, textvariable=search_var, width=30)
    search_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
    
    # Add checkbox for regex mode
    regex_mode = tk.BooleanVar()
    if TTKBOOTSTRAP_AVAILABLE:
        regex_check = ttkb.Checkbutton(search_frame, text="正则表达式", variable=regex_mode)
    else:
        regex_check = ttk.Checkbutton(search_frame, text="正则表达式", variable=regex_mode)
    regex_check.pack(side=tk.LEFT, padx=5)
    
    if TTKBOOTSTRAP_AVAILABLE:
        search_btn = ttkb.Button(search_frame, text="搜索", bootstyle="primary")
        clear_search_btn = ttkb.Button(search_frame, text="清除搜索", bootstyle="secondary")
    else:
        search_btn = ttk.Button(search_frame, text="搜索")
        clear_search_btn = ttk.Button(search_frame, text="清除搜索")
    
    search_btn.pack(side=tk.LEFT, padx=5)
    clear_search_btn.pack(side=tk.LEFT, padx=5)

    # Main content frame
    if TTKBOOTSTRAP_AVAILABLE:
        main_frame = ttkb.Frame(root)
    else:
        main_frame = ttk.Frame(root)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    # Treeview frame (left side)
    if TTKBOOTSTRAP_AVAILABLE:
        tree_frame = ttkb.Frame(main_frame)
    else:
        tree_frame = ttk.Frame(main_frame)
    tree_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    # Create treeview with columns
    if TTKBOOTSTRAP_AVAILABLE:
        treeview = ttkb.Treeview(tree_frame, columns=('serial', 'content', 'timestamp'), show='headings', bootstyle="primary")
    else:
        treeview = ttk.Treeview(tree_frame, columns=('serial', 'content', 'timestamp'), show='headings')
    treeview.heading('serial', text='序号')
    treeview.heading('content', text='内容')
    treeview.heading('timestamp', text='时间')
    
    # Configure column widths
    treeview.column('serial', width=50, anchor=tk.CENTER)
    treeview.column('content', width=300, anchor=tk.W)
    treeview.column('timestamp', width=150, anchor=tk.CENTER)
    
    # Scrollbar for treeview
    if TTKBOOTSTRAP_AVAILABLE:
        tree_scrollbar = ttkb.Scrollbar(tree_frame, orient=tk.VERTICAL, command=treeview.yview)
    else:
        tree_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=treeview.yview)
    treeview.configure(yscrollcommand=tree_scrollbar.set)
    
    treeview.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    tree_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # Detail text frame (right side)
    if TTKBOOTSTRAP_AVAILABLE:
        detail_frame = ttkb.Frame(main_frame)
    else:
        detail_frame = ttk.Frame(main_frame)
    detail_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(10, 0))
    
    if TTKBOOTSTRAP_AVAILABLE:
        ttkb.Label(detail_frame, text="详细信息", font=("Arial", 12, "bold"), bootstyle="inverse-primary").pack()
    else:
        ttk.Label(detail_frame, text="详细信息", font=("Arial", 12, "bold")).pack()
    
    detail_text = tk.Text(detail_frame, width=40, height=20, wrap=tk.WORD)
    if TTKBOOTSTRAP_AVAILABLE:
        detail_scrollbar = ttkb.Scrollbar(detail_frame, orient=tk.VERTICAL, command=detail_text.yview)
    else:
        detail_scrollbar = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=detail_text.yview)
    detail_text.configure(yscrollcommand=detail_scrollbar.set)
    
    detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # Control buttons
    if TTKBOOTSTRAP_AVAILABLE:
        control_frame = ttkb.Frame(root)
    else:
        control_frame = ttk.Frame(root)
    control_frame.pack(pady=5)

    def toggle_button():
        enabled = toggle_auto_advance()
        toggle_advance_btn.config(
            text="关闭自动前进" if enabled else "开启自动前进"
        )
        refresh_treeview(treeview)  # Update display

    if TTKBOOTSTRAP_AVAILABLE:
        toggle_advance_btn = ttkb.Button(control_frame, text="开启自动前进", 
                                       command=toggle_button, bootstyle="success")
    else:
        toggle_advance_btn = ttk.Button(control_frame, text="开启自动前进", 
                                       command=toggle_button)
    toggle_advance_btn.pack(side=tk.LEFT, padx=5)

    if TTKBOOTSTRAP_AVAILABLE:
        reset_btn = ttkb.Button(control_frame, text="重置到最新", 
                              command=lambda: reset_to_newest(treeview), bootstyle="info")
    else:
        reset_btn = ttk.Button(control_frame, text="重置到最新", 
                              command=lambda: reset_to_newest(treeview))
    reset_btn.pack(side=tk.LEFT, padx=5)

    if TTKBOOTSTRAP_AVAILABLE:
        reset_sequence_btn = ttkb.Button(control_frame, text="重置到开始", 
                                       command=lambda: reset_to_start_sequence(treeview), bootstyle="info")
    else:
        reset_sequence_btn = ttk.Button(control_frame, text="重置到开始", 
                                       command=lambda: reset_to_start_sequence(treeview))
    reset_sequence_btn.pack(side=tk.LEFT, padx=5)

    # Standard buttons
    if TTKBOOTSTRAP_AVAILABLE:
        btn_frame = ttkb.Frame(root)
    else:
        btn_frame = ttk.Frame(root)
    btn_frame.pack(pady=5)

    if TTKBOOTSTRAP_AVAILABLE:
        copy_btn = ttkb.Button(btn_frame, text="复制选中", 
                             command=lambda: copy_selected(treeview), bootstyle="primary")
        clear_btn = ttkb.Button(btn_frame, text="清除历史", 
                              command=lambda: clear_history(treeview), bootstyle="danger")
        quit_btn = ttkb.Button(btn_frame, text="退出", command=root.destroy, bootstyle="secondary")
    else:
        copy_btn = ttk.Button(btn_frame, text="复制选中", 
                             command=lambda: copy_selected(treeview))
        clear_btn = ttk.Button(btn_frame, text="清除历史", 
                              command=lambda: clear_history(treeview))
        quit_btn = ttk.Button(btn_frame, text="退出", command=root.destroy)
    
    copy_btn.pack(side=tk.LEFT, padx=5)
    clear_btn.pack(side=tk.LEFT, padx=5)
    quit_btn.pack(side=tk.LEFT, padx=5)

    # Instructions
    instructions = [
        "使用说明:",
        "1. 复制多个项目 (1, 2, 3, 4)",
        "2. 开启自动前进模式", 
        "3. 在需要粘贴的地方",
        "4. 反复按 Ctrl+V: 粘贴 1, 然后 2, 然后 3, 然后 4, 然后循环...",
        "5. 点击列表项查看详细信息",
        "6. 使用搜索功能查找历史记录"
    ]
    
    for instruction in instructions:
        if TTKBOOTSTRAP_AVAILABLE:
            info_label = ttkb.Label(root, text=instruction, font=("Arial", 9), bootstyle="secondary")
        else:
            info_label = ttk.Label(root, text=instruction, font=("Arial", 9), foreground="gray")
        info_label.pack()

    # Bind events
    treeview.bind('<<TreeviewSelect>>', lambda event: on_treeview_select(event, treeview, detail_text))
    search_btn.config(command=lambda: search_history(treeview, search_var, detail_text, regex_mode))
    clear_search_btn.config(command=lambda: [search_var.set(""), refresh_treeview(treeview)])
    search_entry.bind('<Return>', lambda event: search_history(treeview, search_var, detail_text, regex_mode))
    
    # Load existing history and refresh treeview
    load_history_from_file()
    refresh_treeview(treeview)
    
    # Start monitoring threads
    threading.Thread(target=monitor_clipboard, args=(treeview,), daemon=True).start()
    
    # Try to monitor paste events
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass  # No action needed if paste monitoring fails

    root.mainloop()

if __name__ == "__main__":
    main()