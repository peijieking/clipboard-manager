import tkinter as tk
from tkinter import ttk
import pyperclip
import time
import threading
import os
import re
from datetime import datetime
from collections import OrderedDict
import keyboard
import ttkbootstrap as ttkb

history = OrderedDict()
MAX_HISTORY = 20
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False
HISTORY_FILE = "clipboard_history.md"
_auto_select_enabled = True
_selected_item_content = None

def save_history_to_file():
    """Save clipboard history to file"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("# Clipboard History\n\n")
            for i, (text, timestamp) in enumerate(reversed(history.items())):
                time_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
                f.write(f"## {i+1}. {time_str}\n\n")
                f.write(f"{text}\n\n")
                f.write("---\n\n")
    except Exception as e:
        print(f"Save error: {e}")

def load_history_from_file():
    """Load clipboard history from file"""
    global history
    try:
        if not os.path.exists(HISTORY_FILE):
            return
        
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            
        entries = re.split(r'\n---\n\n', content)
        for entry in entries:
            if not entry.strip() or entry.startswith('#'):
                continue
            
            timestamp_match = re.search(r'## \d+\. (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', entry)
            if timestamp_match:
                time_str = timestamp_match.group(1)
                try:
                    timestamp = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S').timestamp()
                    text = re.sub(r'## \d+\. \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\n\n', '', entry).strip()
                    if text and text not in history:
                        history[text] = timestamp
                except Exception as e:
                    print(f"Parse error: {e}")
                    
        while len(history) > MAX_HISTORY:
            history.popitem(last=False)
            
    except Exception as e:
        print(f"Load error: {e}")

def monitor_clipboard(treeview):
    """Background thread: watches clipboard & updates GUI"""
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started, _selected_item_content

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    print(f"Ignoring auto-advance echo: {text[:30]}...")
                    continue
                
                if (auto_advance_enabled and 
                    text in history and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                if text in history:
                    del history[text]
                else:
                    print(f"Added to history: {text[:30]}...")
                    save_history_to_file()
                    _selected_item_content = None
                
                history[text] = current_time
                last_clipboard_change_time = current_time
                
                while len(history) > MAX_HISTORY:
                    history.popitem(last=False)
                    save_history_to_file()
                
                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""
                
                treeview.after(0, lambda: refresh_treeview(treeview))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    """Monitor for Ctrl+V paste events"""
    global auto_advance_enabled
    
    def on_paste():
        if auto_advance_enabled and history:
            advance_to_next_item()
            return
    
    try:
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
    
    if not _paste_sequence_started:
        current_index = 0
        _paste_sequence_started = True
    else:
        current_index = (current_index + 1) % len(items_list)
    
    _auto_advancing = True
    _copying_back = True
    
    current_text = items_list[current_index]
    
    last_clipboard_change_time = time.time()
    _last_auto_advance_text = current_text
    pyperclip.copy(current_text)
    
    def re_enable():
        global _copying_back, _auto_advancing
        time.sleep(1.2)
        _copying_back = False
        _auto_advancing = False
    
    threading.Thread(target=re_enable, daemon=True).start()

def refresh_treeview(treeview):
    """Refresh entire treeview with current history"""
    global _auto_select_enabled, _selected_item_content
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    items_list = list(history.keys())
    
    if not items_list:
        return
    
    for i, item in enumerate(reversed(items_list)):
        display_text = item[:70] + ("..." if len(item) > 70 else "")
        timestamp = history[item]
        time_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
        
        actual_item_index = len(items_list) - 1 - i
        if actual_item_index == current_index:
            display_text = f"-> {display_text}"
        
        treeview.insert("", tk.END, values=(len(items_list) - i, display_text, time_str))
    
    if _auto_select_enabled and items_list:
        active_display_index = len(items_list) - 1 - current_index
        if 0 <= active_display_index < len(treeview.get_children()):
            children = treeview.get_children()
            treeview.selection_set(children[active_display_index])
            treeview.see(children[active_display_index])
    elif _selected_item_content and items_list:
        for i, item in enumerate(reversed(items_list)):
            if item == _selected_item_content:
                display_index = i
                if 0 <= display_index < len(treeview.get_children()):
                    children = treeview.get_children()
                    treeview.selection_set(children[display_index])
                    treeview.see(children[display_index])
                break

def toggle_auto_advance():
    """Toggle auto-advance mode"""
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    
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
        _paste_sequence_started = False
        items_list = list(history.keys())
        newest_item = items_list[current_index]
        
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
        treeview.after(100, lambda: refresh_treeview(treeview))

def reset_to_start_sequence(treeview):
    """Reset to start of paste sequence (oldest item)"""
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started
    if history:
        current_index = 0
        _paste_sequence_started = False
        items_list = list(history.keys())
        oldest_item = items_list[current_index]
        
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
        treeview.after(100, lambda: refresh_treeview(treeview))

def copy_selected(treeview, detail_text):
    """Copy selected item back to clipboard"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started, _auto_select_enabled, _selected_item_content
    
    _auto_select_enabled = True
    _selected_item_content = None
    
    try:
        selection = treeview.selection()
        if selection:
            item = selection[0]
            index = treeview.index(item)
            items_list = list(reversed(list(history.keys())))
            selected_text = items_list[index]
            
            actual_index = len(history) - 1 - index
            current_index = actual_index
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
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    save_history_to_file()
    time.sleep(0.6)
    _clearing = False

def on_treeview_select(event, treeview, detail_text):
    """Handle treeview selection to show details"""
    global _auto_select_enabled, _selected_item_content
    
    _auto_select_enabled = False
    
    try:
        selection = treeview.selection()
        if selection:
            item = selection[0]
            index = treeview.index(item)
            items_list = list(reversed(list(history.keys())))
            selected_text = items_list[index]
            
            _selected_item_content = selected_text
            
            detail_text.config(state=tk.NORMAL)
            detail_text.delete(1.0, tk.END)
            detail_text.insert(tk.END, selected_text)
            detail_text.config(state=tk.DISABLED)
    except Exception as e:
        print(f"Selection error: {e}")

def on_double_click(event, treeview, detail_text):
    """Double-click to copy and show details"""
    try:
        selection = treeview.selection()
        if selection:
            copy_selected(treeview, detail_text)
    except Exception as e:
        print(f"Double-click failed: {e}")

def search_treeview(treeview, search_entry, detail_text, regex_var):
    """Search treeview based on keyword or regex"""
    global _auto_select_enabled
    
    _auto_select_enabled = False
    search_text = search_entry.get().strip()
    
    if not search_text:
        _auto_select_enabled = True
        refresh_treeview(treeview)
        return
    
    items_list = list(history.keys())
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    try:
        if regex_var.get():
            pattern = re.compile(search_text, re.IGNORECASE)
            for i, item in enumerate(reversed(items_list)):
                if pattern.search(item):
                    display_text = item[:70] + ("..." if len(item) > 70 else "")
                    timestamp = history[item]
                    time_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
                    treeview.insert("", tk.END, values=(len(items_list) - i, display_text, time_str))
        else:
            search_lower = search_text.lower()
            for i, item in enumerate(reversed(items_list)):
                if search_lower in item.lower():
                    display_text = item[:70] + ("..." if len(item) > 70 else "")
                    timestamp = history[item]
                    time_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
                    treeview.insert("", tk.END, values=(len(items_list) - i, display_text, time_str))
    except re.error:
        print("Invalid regex pattern")

def clear_search(treeview, search_entry):
    """Clear search and restore full list"""
    global _auto_select_enabled, _selected_item_content
    
    _auto_select_enabled = True
    _selected_item_content = None
    search_entry.delete(0, tk.END)
    refresh_treeview(treeview)

def main():
    root = ttkb.Window(themename="cosmo")
    root.title("Clipboard Manager")
    root.geometry("900x700")
    
    root.attributes('-topmost', True)
    root.attributes('-alpha', 0.95)

    load_history_from_file()

    title_frame = ttk.Frame(root)
    title_frame.pack(pady=10)
    
    title_label = ttk.Label(title_frame, text="Clipboard Manager", 
                           font=("Arial", 16, "bold"))
    title_label.pack()

    status_frame = ttk.Frame(root)
    status_frame.pack(pady=5)
    
    status_label = ttk.Label(status_frame, text="Auto-Advance: OFF", 
                            font=("Arial", 11))
    status_label.pack()

    def update_status():
        status_text = "Auto-Advance: ON" if auto_advance_enabled else "Auto-Advance: OFF"
        status_label.config(text=status_text)
        root.after(1000, update_status)
    
    update_status()

    search_frame = ttk.Frame(root)
    search_frame.pack(pady=5, padx=10, fill=tk.X)
    
    search_label = ttk.Label(search_frame, text="Search:")
    search_label.pack(side=tk.LEFT, padx=5)
    
    search_entry = ttk.Entry(search_frame, width=40)
    search_entry.pack(side=tk.LEFT, padx=5)
    
    regex_var = tk.BooleanVar()
    regex_check = ttk.Checkbutton(search_frame, text="Regex", variable=regex_var)
    regex_check.pack(side=tk.LEFT, padx=5)
    
    search_btn = ttk.Button(search_frame, text="Search", 
                           command=lambda: search_treeview(treeview, search_entry, detail_text, regex_var))
    search_btn.pack(side=tk.LEFT, padx=5)
    
    clear_search_btn = ttk.Button(search_frame, text="Clear", 
                                 command=lambda: clear_search(treeview, search_entry))
    clear_search_btn.pack(side=tk.LEFT, padx=5)

    tree_frame = ttk.Frame(root)
    tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    scrollbar = ttk.Scrollbar(tree_frame)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    treeview = ttk.Treeview(tree_frame, columns=("index", "content", "time"), show="headings")
    treeview.pack(fill=tk.BOTH, expand=True)
    treeview.config(yscrollcommand=scrollbar.set)
    scrollbar.config(command=treeview.yview)
    
    treeview.heading("index", text="序号")
    treeview.heading("content", text="内容")
    treeview.heading("time", text="时间")
    
    treeview.column("index", width=60, anchor=tk.CENTER)
    treeview.column("content", width=400)
    treeview.column("time", width=180)
    
    treeview.bind('<<TreeviewSelect>>', lambda event: on_treeview_select(event, treeview, detail_text))
    treeview.bind('<Double-1>', lambda event: on_double_click(event, treeview, detail_text))

    detail_frame = ttk.LabelFrame(root, text="详细信息")
    detail_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    detail_scrollbar = ttk.Scrollbar(detail_frame)
    detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    detail_text = tk.Text(detail_frame, height=10, wrap=tk.WORD, 
                         yscrollcommand=detail_scrollbar.set)
    detail_text.pack(fill=tk.BOTH, expand=True)
    detail_scrollbar.config(command=detail_text.yview)
    detail_text.config(state=tk.DISABLED)

    control_frame = ttk.Frame(root)
    control_frame.pack(pady=5)

    def toggle_button():
        enabled = toggle_auto_advance()
        toggle_advance_btn.config(
            text="Disable Auto-Advance" if enabled else "Enable Auto-Advance"
        )
        refresh_treeview(treeview)

    toggle_advance_btn = ttk.Button(control_frame, text="Enable Auto-Advance", 
                                   command=toggle_button)
    toggle_advance_btn.pack(side=tk.LEFT, padx=5)

    reset_btn = ttk.Button(control_frame, text="Reset to Newest", 
                          command=lambda: reset_to_newest(treeview))
    reset_btn.pack(side=tk.LEFT, padx=5)

    reset_sequence_btn = ttk.Button(control_frame, text="Reset to Start", 
                                   command=lambda: reset_to_start_sequence(treeview))
    reset_sequence_btn.pack(side=tk.LEFT, padx=5)

    btn_frame = ttk.Frame(root)
    btn_frame.pack(pady=5)

    copy_btn = ttk.Button(btn_frame, text="Copy Selected", 
                         command=lambda: copy_selected(treeview, detail_text))
    copy_btn.pack(side=tk.LEFT, padx=5)

    clear_btn = ttk.Button(btn_frame, text="Clear History", 
                          command=lambda: clear_history(treeview))
    clear_btn.pack(side=tk.LEFT, padx=5)

    quit_btn = ttk.Button(btn_frame, text="Quit", command=root.destroy)
    quit_btn.pack(side=tk.LEFT, padx=5)

    instructions = [
        "Instructions:",
        "1. Copy multiple items (1, 2, 3, 4)",
        "2. Enable Auto-Advance mode", 
        "3. Go where you want to paste",
        "4. Press Ctrl+V repeatedly: pastes 1, then 2, then 3, then 4, then cycles...",
        "5. Use search to filter history items"
    ]
    
    for instruction in instructions:
        info_label = ttk.Label(root, text=instruction, font=("Arial", 9))
        info_label.pack()

    threading.Thread(target=monitor_clipboard, args=(treeview,), daemon=True).start()
    
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass

    refresh_treeview(treeview)
    root.mainloop()

if __name__ == "__main__":
    main()
