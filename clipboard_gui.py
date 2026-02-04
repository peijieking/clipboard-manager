import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import pyperclip
import time
import threading
from collections import OrderedDict
import keyboard
import re
import os
from datetime import datetime

# Use OrderedDict to maintain order + uniqueness
history = OrderedDict()
MAX_HISTORY = 50
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False

# History file path
HISTORY_FILE = "clipboard_history.md"

class ClipboardItem:
    """Represents a clipboard item with content and timestamp"""
    def __init__(self, content):
        self.content = content
        self.timestamp = datetime.now()
        self.id = int(time.time() * 1000)

def load_history_from_file():
    """Load clipboard history from markdown file"""
    global history
    if not os.path.exists(HISTORY_FILE):
        return
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Parse the file to extract clipboard items
        current_content = []
        current_time = None
        
        for line in lines:
            line = line.rstrip('\n')
            if line.startswith('### '):
                # Save previous item if exists
                if current_content and current_time:
                    content = '\n'.join(current_content).strip()
                    if content:
                        item = ClipboardItem(content)
                        item.timestamp = datetime.strptime(current_time, '%Y-%m-%d %H:%M:%S')
                        history[content] = item
                # Start new item
                current_time = line[4:].strip()
                current_content = []
            elif line.startswith('```'):
                continue
            elif line.startswith('---'):
                continue
            else:
                current_content.append(line)
        
        # Save last item
        if current_content and current_time:
            content = '\n'.join(current_content).strip()
            if content:
                item = ClipboardItem(content)
                item.timestamp = datetime.strptime(current_time, '%Y-%m-%d %H:%M:%S')
                history[content] = item
        
        print(f"Loaded {len(history)} items from {HISTORY_FILE}")
    except Exception as e:
        print(f"Error loading history: {e}")

def save_history_to_file():
    """Save clipboard history to markdown file"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("# Clipboard History\n\n")
            f.write(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            
            # Save in reverse order (newest first)
            items_list = list(history.values())
            for item in reversed(items_list):
                f.write(f"### {item.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("```\n")
                f.write(item.content)
                f.write("\n```\n\n")
                f.write("---\n\n")
    except Exception as e:
        print(f"Error saving history: {e}")

def monitor_clipboard(tree, detail_text, status_var):
    """Background thread: watches clipboard & updates GUI"""
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    continue
                
                if (auto_advance_enabled and 
                    text in history and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                if text in history:
                    # Move existing item to the end (most recent) without changing timestamp
                    existing_item = history[text]
                    del history[text]
                    history[text] = existing_item
                    status_var.set(f"Moved to top: {text[:40]}...")
                else:
                    # Create new item with current timestamp
                    item = ClipboardItem(text)
                    history[text] = item
                    status_var.set(f"Added: {text[:40]}...")
                
                last_clipboard_change_time = current_time
                
                # Keep size limited
                while len(history) > MAX_HISTORY:
                    history.popitem(last=False)
                
                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""
                
                # Save to file
                save_history_to_file()
                
                # Refresh GUI
                tree.after(0, lambda: refresh_treeview(tree, detail_text))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def monitor_paste_events():
    """Monitor for Ctrl+V paste events"""
    global auto_advance_enabled
    
    def on_paste():
        if auto_advance_enabled and history:
            advance_to_next_item()
    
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

def refresh_treeview(tree, detail_text):
    """Refresh treeview with current history"""
    # Clear current items
    for item in tree.get_children():
        tree.delete(item)
    
    items_list = list(history.items())
    total_count = len(items_list)
    
    if not items_list:
        detail_text.delete('1.0', tk.END)
        detail_text.insert('1.0', "No clipboard history yet.\nCopy some text to get started!")
        return
    
    # Show most recent first, with correct numbering (newest = highest number)
    for display_idx, (content, item) in enumerate(reversed(items_list), 1):
        # Calculate the correct serial number: newest item gets the highest number
        serial_number = total_count - display_idx + 1
        
        # Truncate content for display
        display_content = content[:50] + ("..." if len(content) > 50 else "")
        display_content = display_content.replace('\n', ' ')
        
        time_str = item.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        
        # Highlight current active item
        tags = ()
        actual_item_index = len(items_list) - display_idx
        if actual_item_index == current_index:
            tags = ('active',)
        
        tree.insert('', 'end', values=(serial_number, display_content, time_str), tags=tags)
    
    # Configure tag for active item
    tree.tag_configure('active', background='#2ecc71', foreground='white')

def on_tree_select(event, tree, detail_text):
    """Handle treeview selection change"""
    selection = tree.selection()
    if not selection:
        return
    
    item = selection[0]
    values = tree.item(item, 'values')
    if not values:
        return
    
    serial_number = int(values[0])
    display_content = values[1]
    time_str = values[2]
    
    # Calculate actual index from serial number
    total_count = len(history)
    actual_idx = serial_number - 1
    items_list = list(history.values())
    
    if 0 <= actual_idx < len(items_list):
        item_data = items_list[actual_idx]
        
        # Update detail text with all column information
        detail_text.delete('1.0', tk.END)
        detail_info = f"""【详细信息】

序号: {serial_number}
时间: {time_str}
内容长度: {len(item_data.content)} 字符

【完整内容】
{item_data.content}
"""
        detail_text.insert('1.0', detail_info)

def copy_selected(tree, status_var):
    """Copy selected item back to clipboard"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
    
    try:
        selection = tree.selection()
        if not selection:
            status_var.set("No item selected")
            return
        
        item = selection[0]
        values = tree.item(item, 'values')
        serial_number = int(values[0])
        
        # Serial number directly corresponds to the index in history (1-based)
        actual_idx = serial_number - 1
        
        items_list = list(history.keys())
        
        if 0 <= actual_idx < len(items_list):
            selected_text = items_list[actual_idx]
            current_index = actual_idx
            _paste_sequence_started = False
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(selected_text)
            
            status_var.set(f"Copied: {selected_text[:40]}...")
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            
    except Exception as e:
        status_var.set(f"Copy failed: {e}")

def clear_history(tree, detail_text, status_var):
    """Clear history + treeview"""
    global history, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")
    
    for item in tree.get_children():
        tree.delete(item)
    
    detail_text.delete('1.0', tk.END)
    detail_text.insert('1.0', "History cleared.")
    
    # Save empty history
    save_history_to_file()
    
    time.sleep(0.6)
    _clearing = False
    status_var.set("History cleared")

def search_history(tree, detail_text, search_var, regex_var, status_var):
    """Search clipboard history"""
    search_term = search_var.get().strip()
    
    if not search_term:
        refresh_treeview(tree, detail_text)
        status_var.set("Showing all items")
        return
    
    use_regex = regex_var.get()
    
    # Clear current items
    for item in tree.get_children():
        tree.delete(item)
    
    items_list = list(history.items())
    total_count = len(items_list)
    match_count = 0
    
    try:
        if use_regex:
            pattern = re.compile(search_term, re.IGNORECASE)
        
        for display_idx, (content, item) in enumerate(reversed(items_list), 1):
            display_content = content[:50] + ("..." if len(content) > 50 else "")
            display_content = display_content.replace('\n', ' ')
            
            match = False
            if use_regex:
                match = bool(pattern.search(content))
            else:
                match = search_term.lower() in content.lower()
            
            if match:
                match_count += 1
                # Calculate correct serial number
                serial_number = total_count - display_idx + 1
                time_str = item.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                tree.insert('', 'end', values=(serial_number, display_content, time_str))
        
        status_var.set(f"Found {match_count} matches")
        
    except re.error as e:
        status_var.set(f"Invalid regex: {e}")

def reset_to_newest(tree, detail_text, status_var):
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
        
        status_var.set(f"Reset to newest: {newest_item[:40]}...")
        
        refresh_treeview(tree, detail_text)
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()

def reset_to_start_sequence(tree, detail_text, status_var):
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
        
        status_var.set(f"Reset to start: {oldest_item[:40]}...")
        
        refresh_treeview(tree, detail_text)
        
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.0)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()

def toggle_auto_advance(toggle_btn, status_var):
    """Toggle auto-advance mode"""
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    
    if auto_advance_enabled:
        toggle_btn.config(text="Disable Auto-Advance", bootstyle="success")
        status_var.set("Auto-advance enabled! Press Ctrl+V repeatedly to cycle through items.")
    else:
        toggle_btn.config(text="Enable Auto-Advance", bootstyle="info")
        status_var.set("Auto-advance disabled.")
    
    return auto_advance_enabled

def main():
    # Load history from file
    load_history_from_file()
    
    # Create ttkbootstrap window
    root = ttkb.Window(themename="darkly")
    root.title("Clipboard History Manager")
    root.geometry("900x700")
    root.minsize(800, 600)
    
    # Status variable
    status_var = tk.StringVar(value="Ready")
    
    # Main container with padding
    main_frame = ttkb.Frame(root, padding=10)
    main_frame.pack(fill=BOTH, expand=True)
    
    # Title
    title_label = ttkb.Label(main_frame, text="Clipboard History Manager", 
                             font=("Helvetica", 18, "bold"))
    title_label.pack(pady=(0, 10))
    
    # Search frame
    search_frame = ttkb.Frame(main_frame)
    search_frame.pack(fill=X, pady=(0, 10))
    
    search_var = tk.StringVar()
    regex_var = tk.BooleanVar(value=False)
    
    search_label = ttkb.Label(search_frame, text="Search:")
    search_label.pack(side=LEFT, padx=(0, 5))
    
    search_entry = ttkb.Entry(search_frame, textvariable=search_var, width=40)
    search_entry.pack(side=LEFT, padx=(0, 5))
    
    search_btn = ttkb.Button(search_frame, text="Search", 
                             command=lambda: search_history(tree, detail_text, search_var, regex_var, status_var),
                             bootstyle="primary")
    search_btn.pack(side=LEFT, padx=(0, 5))
    
    clear_search_btn = ttkb.Button(search_frame, text="Clear", 
                                   command=lambda: [search_var.set(""), 
                                                   refresh_treeview(tree, detail_text),
                                                   status_var.set("Showing all items")],
                                   bootstyle="secondary")
    clear_search_btn.pack(side=LEFT, padx=(0, 10))
    
    regex_check = ttkb.Checkbutton(search_frame, text="Regex", variable=regex_var)
    regex_check.pack(side=LEFT)
    
    # Content frame (Treeview + Detail)
    content_frame = ttkb.Frame(main_frame)
    content_frame.pack(fill=BOTH, expand=True, pady=(0, 10))
    
    # Treeview frame
    tree_frame = ttkb.Frame(content_frame)
    tree_frame.pack(side=LEFT, fill=BOTH, expand=True)
    
    # Treeview with scrollbar
    tree_scroll = ttkb.Scrollbar(tree_frame, orient=VERTICAL)
    tree_scroll.pack(side=RIGHT, fill=Y)
    
    tree = ttkb.Treeview(tree_frame, columns=("No.", "Content", "Time"), 
                         show="headings", yscrollcommand=tree_scroll.set,
                         height=15)
    tree.pack(side=LEFT, fill=BOTH, expand=True)
    tree_scroll.config(command=tree.yview)
    
    # Configure treeview columns
    tree.heading("No.", text="No.")
    tree.heading("Content", text="Content")
    tree.heading("Time", text="Time")
    
    tree.column("No.", width=50, anchor=CENTER)
    tree.column("Content", width=400)
    tree.column("Time", width=80, anchor=CENTER)
    
    # Bind selection event
    tree.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, tree, detail_text))
    
    # Detail frame
    detail_frame = ttkb.LabelFrame(content_frame, text="Details", padding=5)
    detail_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(10, 0))
    
    detail_scroll = ttkb.Scrollbar(detail_frame, orient=VERTICAL)
    detail_scroll.pack(side=RIGHT, fill=Y)
    
    detail_text = tk.Text(detail_frame, wrap=tk.WORD, yscrollcommand=detail_scroll.set,
                          font=("Consolas", 10), height=15, width=40)
    detail_text.pack(side=LEFT, fill=BOTH, expand=True)
    detail_scroll.config(command=detail_text.yview)
    
    # Control buttons frame
    control_frame = ttkb.Frame(main_frame)
    control_frame.pack(fill=X, pady=(0, 10))
    
    toggle_btn = ttkb.Button(control_frame, text="Enable Auto-Advance",
                             command=lambda: [toggle_auto_advance(toggle_btn, status_var),
                                            root.after(100, lambda: refresh_treeview(tree, detail_text))],
                             bootstyle="info")
    toggle_btn.pack(side=LEFT, padx=(0, 5))
    
    copy_btn = ttkb.Button(control_frame, text="Copy Selected",
                           command=lambda: [copy_selected(tree, status_var),
                                          root.after(100, lambda: refresh_treeview(tree, detail_text))],
                           bootstyle="primary")
    copy_btn.pack(side=LEFT, padx=5)
    
    reset_newest_btn = ttkb.Button(control_frame, text="Reset to Newest",
                                   command=lambda: reset_to_newest(tree, detail_text, status_var),
                                   bootstyle="warning")
    reset_newest_btn.pack(side=LEFT, padx=5)
    
    reset_start_btn = ttkb.Button(control_frame, text="Reset to Start",
                                  command=lambda: reset_to_start_sequence(tree, detail_text, status_var),
                                  bootstyle="warning")
    reset_start_btn.pack(side=LEFT, padx=5)
    
    clear_btn = ttkb.Button(control_frame, text="Clear History",
                            command=lambda: clear_history(tree, detail_text, status_var),
                            bootstyle="danger")
    clear_btn.pack(side=LEFT, padx=5)
    
    # Status bar
    status_bar = ttkb.Label(main_frame, textvariable=status_var, 
                            bootstyle="secondary", relief=SUNKEN, anchor=W)
    status_bar.pack(fill=X, pady=(5, 0))
    
    # Instructions
    instructions = ttkb.Label(main_frame, 
                              text="Instructions: Copy text to add to history. Click items to view details. Enable Auto-Advance to cycle through items with Ctrl+V.",
                              font=("Helvetica", 9), bootstyle="secondary")
    instructions.pack(pady=(5, 0))
    
    # Initial refresh
    refresh_treeview(tree, detail_text)
    
    # Start monitoring threads
    threading.Thread(target=monitor_clipboard, args=(tree, detail_text, status_var), daemon=True).start()
    
    # Try to monitor paste events
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        status_var.set("Warning: Could not monitor paste events")
    
    root.mainloop()

if __name__ == "__main__":
    main()
