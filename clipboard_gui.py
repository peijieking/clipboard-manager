import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import pyperclip
import time
import threading
import re
import os
from datetime import datetime

history = []
MAX_HISTORY = 100
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False
_last_auto_advance_text = ""
_paste_sequence_started = False
HISTORY_FILE = "clipboard_history.md"

def load_history_from_file():
    global history
    if not os.path.exists(HISTORY_FILE):
        return
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        
        entries = re.split(r'\n---\n', content)
        loaded_history = []
        
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            
            id_match = re.search(r'^##\s+Entry\s+#(\d+)', entry, re.MULTILINE)
            time_match = re.search(r'^- Time:\s+(.+)$', entry, re.MULTILINE)
            content_match = re.search(r'^### Content\n(.+)$', entry, re.MULTILINE | re.DOTALL)
            
            if id_match and time_match and content_match:
                entry_content = content_match.group(1).strip()
                entry_time = time_match.group(1).strip()
                
                loaded_history.append({
                    'id': len(loaded_history) + 1,
                    'content': entry_content,
                    'timestamp': entry_time
                })
        
        if loaded_history:
            history = loaded_history[-MAX_HISTORY:]
            for i, item in enumerate(history):
                item['id'] = i + 1
            print(f"Loaded {len(history)} items from {HISTORY_FILE}")
            
    except Exception as e:
        print(f"Error loading history: {e}")

def save_history_to_file():
    global history
    if not history:
        return
    
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            for i, item in enumerate(history):
                f.write(f"## Entry #{item['id']}\n")
                f.write(f"- Time: {item['timestamp']}\n")
                f.write(f"- Length: {len(item['content'])} characters\n")
                f.write(f"\n### Content\n")
                f.write(f"{item['content']}\n")
                if i < len(history) - 1:
                    f.write("\n---\n\n")
    except Exception as e:
        print(f"Error saving history: {e}")

def format_time(timestamp=None):
    if timestamp is None:
        timestamp = time.time()
    return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')

def monitor_clipboard(treeview):
    global _clearing, _copying_back, current_index, last_clipboard_change_time
    global _auto_advancing, _last_auto_advance_text, _paste_sequence_started, history

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    continue
                
                if (auto_advance_enabled and 
                    any(item['content'] == text for item in history) and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                existing_index = None
                for i, item in enumerate(history):
                    if item['content'] == text:
                        existing_index = i
                        break
                
                if existing_index is not None:
                    del history[existing_index]
                else:
                    print(f"Added to history: {text[:50]}...")
                
                history.append({
                    'id': len(history) + 1,
                    'content': text,
                    'timestamp': format_time(current_time)
                })
                
                last_clipboard_change_time = current_time
                
                while len(history) > MAX_HISTORY:
                    history.pop(0)
                
                for i, item in enumerate(history):
                    item['id'] = i + 1
                
                current_index = 0
                _paste_sequence_started = False
                _last_auto_advance_text = ""
                
                save_history_to_file()
                
                treeview.after(0, lambda: refresh_treeview(treeview))
                
        except Exception as e:
            print(f"Clipboard error: {e}")
        time.sleep(0.5)

def refresh_treeview(treeview, search_term=None, use_regex=False):
    for item in treeview.get_children():
        treeview.delete(item)
    
    if not history:
        return
    
    display_list = history
    current_index_display = current_index
    
    if search_term and search_term.strip():
        display_list = []
        for item in history:
            try:
                if use_regex:
                    if re.search(search_term, item['content'], re.IGNORECASE):
                        display_list.append(item)
                else:
                    if search_term.lower() in item['content'].lower():
                        display_list.append(item)
            except re.error:
                if search_term.lower() in item['content'].lower():
                    display_list.append(item)
    
    for i, item in enumerate(reversed(display_list)):
        display_content = item['content'][:70].replace('\n', ' ').replace('\r', '')
        if len(item['content']) > 70:
            display_content += "..."
        
        display_index = item['id']
        actual_item_index = len(display_list) - 1 - i
        
        if search_term:
            treeview.insert('', tk.END, values=(
                display_index,
                display_content,
                item['timestamp']
            ), iid=str(item['id']))
        else:
            treeview.insert('', tk.END, values=(
                display_index,
                display_content,
                item['timestamp']
            ), iid=str(item['id']))

def show_detail(event, treeview, detail_text):
    selection = treeview.selection()
    if not selection:
        return
    
    item_id = selection[0]
    item_values = treeview.item(item_id, 'values')
    if not item_values:
        return
    
    display_id = int(item_values[0])
    
    for item in history:
        if item['id'] == display_id:
            detail_text.delete(1.0, tk.END)
            detail_text.insert(tk.END, f"=== Entry #{item['id']} ===\n")
            detail_text.insert(tk.END, f"Time: {item['timestamp']}\n")
            detail_text.insert(tk.END, f"Length: {len(item['content'])} characters\n")
            detail_text.insert(tk.END, f"\n=== Content ===\n\n")
            detail_text.insert(tk.END, item['content'])
            break

def monitor_paste_events():
    global auto_advance_enabled
    
    def on_paste():
        if auto_advance_enabled and history:
            advance_to_next_item()
            return
    
    try:
        import keyboard
        keyboard.add_hotkey("ctrl+v", on_paste, suppress=False)
        print("Paste monitoring enabled - Ctrl+V will auto-advance!")
        return True
    except Exception as e:
        print(f"Could not monitor paste events: {e}")
        return False

def advance_to_next_item():
    global current_index, _copying_back, _auto_advancing, last_clipboard_change_time
    global _last_auto_advance_text, _paste_sequence_started, history
    
    if not history or not auto_advance_enabled:
        return
    
    items_list = history
    if len(items_list) == 0:
        return
    
    if not _paste_sequence_started:
        current_index = 0
        _paste_sequence_started = True
    else:
        current_index = (current_index + 1) % len(items_list)
    
    _auto_advancing = True
    _copying_back = True
    
    current_text = items_list[current_index]['content']
    
    last_clipboard_change_time = time.time()
    _last_auto_advance_text = current_text
    pyperclip.copy(current_text)
    
    def re_enable():
        global _copying_back, _auto_advancing
        time.sleep(1.2)
        _copying_back = False
        _auto_advancing = False
    
    threading.Thread(target=re_enable, daemon=True).start()

def toggle_auto_advance():
    global auto_advance_enabled, _paste_sequence_started
    auto_advance_enabled = not auto_advance_enabled
    _paste_sequence_started = False
    
    if auto_advance_enabled:
        print("Auto-advance enabled! Each Ctrl+V will move to the next item automatically!")
    else:
        print("Auto-advance disabled - normal clipboard behavior")
    
    return auto_advance_enabled

def copy_selected(treeview):
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started, history
    
    try:
        selection = treeview.selection()
        if selection:
            item_id = selection[0]
            item_values = treeview.item(item_id, 'values')
            if not item_values:
                return
            
            display_id = int(item_values[0])
            
            selected_item = None
            for i, item in enumerate(history):
                if item['id'] == display_id:
                    selected_item = item
                    current_index = i
                    break
            
            if selected_item is None:
                return
            
            _paste_sequence_started = False
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(selected_item['content'])
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            
    except Exception as e:
        print(f"Copy failed: {e}")

def clear_history(treeview, detail_text):
    global history, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")
    
    for item in treeview.get_children():
        treeview.delete(item)
    
    detail_text.delete(1.0, tk.END)
    detail_text.insert(tk.END, "History cleared.")
    
    if os.path.exists(HISTORY_FILE):
        try:
            os.remove(HISTORY_FILE)
        except:
            pass
    
    time.sleep(0.6)
    _clearing = False

def perform_search(treeview, search_var, regex_var):
    search_term = search_var.get()
    use_regex = regex_var.get()
    refresh_treeview(treeview, search_term, use_regex)

def on_double_click(event, treeview):
    try:
        region = treeview.identify("region", event.x, event.y)
        if region == "cell":
            copy_selected(treeview)
    except Exception as e:
        print(f"Double-click failed: {e}")

def main():
    load_history_from_file()
    
    app = ttkb.Window(
        title="Clipboard History Manager",
        themename="flatly",
        size=(900, 700),
        resizable=(True, True)
    )
    
    app.attributes('-topmost', True)
    app.attributes('-alpha', 0.98)
    
    main_frame = ttk.Frame(app, padding=10)
    main_frame.pack(fill=BOTH, expand=YES)
    
    title_label = ttk.Label(
        main_frame, 
        text="📋 Clipboard History Manager", 
        font=("Segoe UI", 18, "bold")
    )
    title_label.pack(pady=(0, 10))
    
    status_frame = ttk.Frame(main_frame)
    status_frame.pack(fill=X, pady=(0, 10))
    
    status_label = ttk.Label(
        status_frame, 
        text="Auto-Advance: OFF", 
        font=("Segoe UI", 11),
        bootstyle="danger"
    )
    status_label.pack(side=LEFT, padx=5)
    
    count_label = ttk.Label(
        status_frame,
        text=f"Items: {len(history)}/{MAX_HISTORY}",
        font=("Segoe UI", 10)
    )
    count_label.pack(side=RIGHT, padx=5)
    
    def update_status():
        status_text = "Auto-Advance: ON" if auto_advance_enabled else "Auto-Advance: OFF"
        style = "success" if auto_advance_enabled else "danger"
        status_label.config(text=status_text, bootstyle=style)
        count_label.config(text=f"Items: {len(history)}/{MAX_HISTORY}")
        app.after(1000, update_status)
    
    update_status()
    
    search_frame = ttk.LabelFrame(main_frame, text="🔍 Search", padding=10)
    search_frame.pack(fill=X, pady=(0, 10))
    
    search_var = tk.StringVar()
    regex_var = tk.BooleanVar(value=False)
    
    search_entry = ttk.Entry(
        search_frame, 
        textvariable=search_var,
        font=("Segoe UI", 11),
        width=50
    )
    search_entry.pack(side=LEFT, fill=X, expand=YES, padx=(0, 10))
    
    regex_check = ttk.Checkbutton(
        search_frame,
        text="Regex",
        variable=regex_var,
        bootstyle="round-toggle"
    )
    regex_check.pack(side=LEFT, padx=5)
    
    search_btn = ttk.Button(
        search_frame,
        text="Search",
        command=lambda: perform_search(treeview, search_var, regex_var),
        bootstyle="primary"
    )
    search_btn.pack(side=LEFT, padx=5)
    
    clear_search_btn = ttk.Button(
        search_frame,
        text="Clear",
        command=lambda: [search_var.set(""), refresh_treeview(treeview)],
        bootstyle="secondary"
    )
    clear_search_btn.pack(side=LEFT, padx=5)
    
    search_entry.bind('<Return>', lambda e: perform_search(treeview, search_var, regex_var))
    
    paned_window = ttk.PanedWindow(main_frame, orient=VERTICAL)
    paned_window.pack(fill=BOTH, expand=YES, pady=(0, 10))
    
    tree_frame = ttk.LabelFrame(main_frame, text="📜 Clipboard History", padding=5)
    tree_frame.pack(fill=BOTH, expand=YES, pady=(0, 10))
    
    columns = ('#1', '#2', '#3')
    treeview = ttk.Treeview(
        tree_frame,
        columns=columns,
        show='headings',
        height=10,
        bootstyle="primary"
    )
    
    treeview.heading('#1', text='#', anchor=CENTER)
    treeview.heading('#2', text='Content', anchor=W)
    treeview.heading('#3', text='Time', anchor=CENTER)
    
    treeview.column('#1', width=50, anchor=CENTER, stretch=NO)
    treeview.column('#2', width=500, anchor=W, stretch=YES)
    treeview.column('#3', width=150, anchor=CENTER, stretch=NO)
    
    tree_scroll_y = ttk.Scrollbar(tree_frame, orient=VERTICAL, command=treeview.yview)
    tree_scroll_x = ttk.Scrollbar(tree_frame, orient=HORIZONTAL, command=treeview.xview)
    treeview.configure(yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)
    
    treeview.grid(row=0, column=0, sticky=NSEW)
    tree_scroll_y.grid(row=0, column=1, sticky=NS)
    tree_scroll_x.grid(row=1, column=0, sticky=EW)
    
    tree_frame.grid_rowconfigure(0, weight=1)
    tree_frame.grid_columnconfigure(0, weight=1)
    
    detail_frame = ttk.LabelFrame(main_frame, text="📝 Detail View", padding=5)
    detail_frame.pack(fill=BOTH, expand=YES, pady=(0, 10))
    
    detail_text = scrolledtext.ScrolledText(
        detail_frame,
        font=("Consolas", 10),
        wrap=tk.WORD,
        height=8,
        bg='#f8f9fa',
        fg='#212529'
    )
    detail_text.pack(fill=BOTH, expand=YES)
    detail_text.insert(tk.END, "Click on an item in the list to see details...")
    
    treeview.bind('<<TreeviewSelect>>', lambda e: show_detail(e, treeview, detail_text))
    treeview.bind('<Double-1>', lambda e: on_double_click(e, treeview))
    
    control_frame = ttk.Frame(main_frame)
    control_frame.pack(fill=X, pady=(0, 5))
    
    def toggle_button():
        enabled = toggle_auto_advance()
        btn_text = "Disable Auto-Advance" if enabled else "Enable Auto-Advance"
        btn_style = "success" if enabled else "danger"
        toggle_advance_btn.config(text=btn_text, bootstyle=btn_style)
        refresh_treeview(treeview)
    
    toggle_advance_btn = ttk.Button(
        control_frame,
        text="Enable Auto-Advance",
        command=toggle_button,
        bootstyle="danger"
    )
    toggle_advance_btn.pack(side=LEFT, padx=5)
    
    def reset_to_newest():
        global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started, history
        if history:
            current_index = len(history) - 1
            _paste_sequence_started = False
            newest_item = history[current_index]
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(newest_item['content'])
            
            print(f"Reset to newest: {newest_item['content'][:50]}")
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
    
    reset_btn = ttk.Button(
        control_frame,
        text="Reset to Newest",
        command=lambda: [reset_to_newest(), app.after(100, lambda: refresh_treeview(treeview))],
        bootstyle="info"
    )
    reset_btn.pack(side=LEFT, padx=5)
    
    def reset_to_start_sequence():
        global current_index, _copying_back, _auto_advancing, last_clipboard_change_time, _paste_sequence_started, history
        if history:
            current_index = 0
            _paste_sequence_started = False
            oldest_item = history[current_index]
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(oldest_item['content'])
            
            print(f"Reset to start of sequence: {oldest_item['content'][:50]}")
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
    
    reset_sequence_btn = ttk.Button(
        control_frame,
        text="Reset to Start",
        command=lambda: [reset_to_start_sequence(), app.after(100, lambda: refresh_treeview(treeview))],
        bootstyle="success"
    )
    reset_sequence_btn.pack(side=LEFT, padx=5)
    
    btn_frame = ttk.Frame(main_frame)
    btn_frame.pack(fill=X, pady=5)
    
    copy_btn = ttk.Button(
        btn_frame,
        text="📋 Copy Selected",
        command=lambda: [copy_selected(treeview), app.after(100, lambda: refresh_treeview(treeview))],
        bootstyle="primary"
    )
    copy_btn.pack(side=LEFT, padx=5)
    
    save_btn = ttk.Button(
        btn_frame,
        text="💾 Save History",
        command=lambda: [save_history_to_file(), messagebox.showinfo("Saved", f"History saved to {HISTORY_FILE}")],
        bootstyle="info"
    )
    save_btn.pack(side=LEFT, padx=5)
    
    clear_btn = ttk.Button(
        btn_frame,
        text="🗑️ Clear History",
        command=lambda: clear_history(treeview, detail_text),
        bootstyle="danger"
    )
    clear_btn.pack(side=LEFT, padx=5)
    
    quit_btn = ttk.Button(
        btn_frame,
        text="❌ Quit",
        command=app.destroy,
        bootstyle="secondary"
    )
    quit_btn.pack(side=LEFT, padx=5)
    
    instructions_frame = ttk.LabelFrame(main_frame, text="📖 Instructions", padding=10)
    instructions_frame.pack(fill=X, pady=5)
    
    instructions = [
        "• Copy any text, and it will be automatically added to the history",
        "• Double-click an item to copy it back to clipboard",
        "• Single-click an item to view its full content in the detail panel",
        "• Use the search box to filter items (supports regex when checked)",
        "• Enable Auto-Advance to cycle through items with Ctrl+V",
        f"• History is automatically saved to {HISTORY_FILE}"
    ]
    
    for instruction in instructions:
        ttk.Label(
            instructions_frame,
            text=instruction,
            font=("Segoe UI", 9)
        ).pack(anchor=W)
    
    refresh_treeview(treeview)
    
    threading.Thread(target=monitor_clipboard, args=(treeview,), daemon=True).start()
    
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass
    
    app.mainloop()

if __name__ == "__main__":
    main()
