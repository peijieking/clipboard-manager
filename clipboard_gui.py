import tkinter as tk
import pyperclip
import time
import threading
import re
from collections import OrderedDict
import keyboard
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# Use OrderedDict to maintain order + uniqueness
# Format: {text: timestamp}
history = OrderedDict()
MAX_HISTORY = 20
_clearing = False
_copying_back = False
current_index = 0
auto_advance_enabled = False
last_clipboard_change_time = 0
_auto_advancing = False  # New flag to prevent monitor interference during auto-advance
_last_auto_advance_text = ""  # Track what was last set by auto-advance
_paste_sequence_started = False  # Track if we're in an active paste sequence
_search_text = ""  # Store current search text
_use_regex = False  # Store current regex mode

def save_history():
    """Save clipboard history to file"""
    try:
        with open("clipboard_history.md", "w", encoding="utf-8") as f:
            f.write("# Clipboard History\n\n")
            f.write(f"Last updated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            
            items_list = list(history.keys())
            for i, text in enumerate(reversed(items_list)):
                timestamp = history[text]
                time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))
                # Show first line in title
                first_line = text.split('\n')[0]
                display_title = first_line[:30] + ("..." if len(first_line) > 30 else "")
                f.write(f"## {i+1}. {time_str} - {display_title}\n\n")
                f.write(f"```\n")
                f.write(text)
                f.write("\n```\n\n")
        print("History saved to clipboard_history.md")
    except Exception as e:
        print(f"Failed to save history: {e}")

def monitor_clipboard(treeview):
    """Background thread: watches clipboard & updates GUI"""
    global _clearing, _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text, _paste_sequence_started

    while True:
        try:
            text = pyperclip.paste()
            current_time = time.time()
            
            # Don't process clipboard changes during auto-advance or manual copying
            if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                
                # Check if this is the same text we just set via auto-advance
                if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                    print(f"Ignoring auto-advance echo: {text[:30]}...")
                    continue
                
                # Check if this might be a paste of existing history item
                # If auto-advance is enabled and this text is already in history,
                # and it happened recently after our last clipboard change,
                # then it's likely a paste - don't re-add it
                if (auto_advance_enabled and 
                    text in history and 
                    current_time - last_clipboard_change_time < 2.0):
                    continue
                
                # If item already exists and this isn't a recent paste, don't update
                # Only add new items
                if text not in history:
                    print(f"Added to history: {text[:30]}...")
                    
                    # Add to end (most recent)
                    history[text] = current_time
                    last_clipboard_change_time = current_time
                    
                    # Keep size limited
                    while len(history) > MAX_HISTORY:
                        history.popitem(last=False)
                    
                    # Reset to start of sequence for next paste session
                    current_index = 0  # Start from the oldest item
                    _paste_sequence_started = False  # Reset paste sequence
                    
                    # Clear the auto-advance tracking since this is a new item
                    _last_auto_advance_text = ""
                    
                    # Refresh GUI with current search params
                    treeview.after(0, lambda: refresh_treeview(treeview))
                    # Save history
                    treeview.after(0, save_history)
                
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

def refresh_treeview(treeview, search_text=None, use_regex=None):
    """Refresh entire treeview with current history"""
    global _search_text, _use_regex
    
    # Use stored search params if not provided
    if search_text is None:
        search_text = _search_text
    if use_regex is None:
        use_regex = _use_regex
    
    # Clear existing items
    for item in treeview.get_children():
        treeview.delete(item)
    
    items_list = list(history.keys())
    
    if not items_list:
        return
    
    # Show most recent first in display
    for i, text in enumerate(reversed(items_list)):
        timestamp = history[text]
        time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))
        # Only show first line
        first_line = text.split('\n')[0]
        display_text = first_line[:50] + ("..." if len(first_line) > 50 else "")
        
        # Check if item matches search
        if search_text:
            if use_regex:
                try:
                    if not re.search(search_text, text, re.IGNORECASE):
                        continue
                except re.error:
                    pass
            else:
                if search_text.lower() not in text.lower():
                    continue
        
        # Insert into treeview (index, content, time)
        treeview.insert('', tk.END, values=(i+1, display_text, time_str))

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

def reset_to_newest():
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

def reset_to_start_sequence():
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

def copy_selected(treeview, details_text):
    """Copy selected item back to clipboard"""
    global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
    
    try:
        selection = treeview.selection()
        if selection:
            item = treeview.item(selection[0])
            display_text = item['values'][1]
            
            # Find the actual text in history (display_text might be truncated)
            items_list = list(reversed(list(history.keys())))
            selected_text = None
            for text in items_list:
                disp = text[:50] + ("..." if len(text) > 50 else "")
                if disp == display_text:
                    selected_text = text
                    break
            
            if selected_text:
                # Update current index to match selection (convert from display order to actual order)
                actual_index = len(history) - 1 - items_list.index(selected_text)
                current_index = actual_index
                _paste_sequence_started = False  # Reset paste sequence
                
                _copying_back = True
                _auto_advancing = True  # Prevent monitor interference
                last_clipboard_change_time = time.time()
                pyperclip.copy(selected_text)
                
                # Update details view
                details_text.delete(1.0, tk.END)
                details_text.insert(tk.END, selected_text)
                
                def re_enable():
                    global _copying_back, _auto_advancing
                    time.sleep(1.0)
                    _copying_back = False
                    _auto_advancing = False
                
                threading.Thread(target=re_enable, daemon=True).start()
            
    except Exception as e:
        print(f"Copy failed: {e}")

def clear_history(treeview, details_text):
    """Clear history + treeview"""
    global history, _clearing, current_index, _paste_sequence_started
    _clearing = True
    history.clear()
    current_index = 0
    _paste_sequence_started = False
    pyperclip.copy("")
    for item in treeview.get_children():
        treeview.delete(item)
    details_text.delete(1.0, tk.END)
    time.sleep(0.6)
    _clearing = False
    

def on_double_click(event, treeview, details_text):
    """Double-click to copy and set as current"""
    try:
        item = treeview.identify_row(event.y)
        if item:
            treeview.selection_clear()
            treeview.selection_set(item)
            treeview.focus(item)
            treeview.after(10, lambda: copy_selected(treeview, details_text))
    except Exception as e:
        print(f"Double-click failed: {e}")

def on_treeview_select(event, treeview, details_text):
    """Show details when treeview item is selected"""
    try:
        selection = treeview.selection()
        if selection:
            item = treeview.item(selection[0])
            display_text = item['values'][1]
            
            # Find the actual text in history
            items_list = list(reversed(list(history.keys())))
            selected_text = None
            for text in items_list:
                disp = text[:50] + ("..." if len(text) > 50 else "")
                if disp == display_text:
                    selected_text = text
                    break
            
            if selected_text:
                details_text.delete(1.0, tk.END)
                details_text.insert(tk.END, selected_text)
    except Exception as e:
        print(f"Selection failed: {e}")

def main():
    root = ttk.Window(themename="darkly")
    root.title("Auto-Advance Clipboard Manager")
    root.geometry("900x700")
    
    root.attributes('-topmost', True)
    root.attributes('-alpha', 0.95)

    # Title
    title_frame = ttk.Frame(root)
    title_frame.pack(pady=10, fill=tk.X)
    
    title_label = ttk.Label(title_frame, text="Auto-Advance Clipboard Manager", 
                          font=("Helvetica", 16, "bold"))
    title_label.pack()

    # Status frame
    status_frame = ttk.Frame(root)
    status_frame.pack(pady=5, fill=tk.X, padx=20)
    
    status_label = ttk.Label(status_frame, text="Auto-Advance: OFF", 
                           font=("Helvetica", 12), bootstyle="danger")
    status_label.pack()

    def update_status():
        status_text = "Auto-Advance: ON" if auto_advance_enabled else "Auto-Advance: OFF"
        bootstyle = "success" if auto_advance_enabled else "danger"
        status_label.config(text=status_text, bootstyle=bootstyle)
        root.after(1000, update_status)  # Update every second
    
    update_status()

    # Search frame
    search_frame = ttk.Frame(root)
    search_frame.pack(pady=5, fill=tk.X, padx=20)
    
    search_label = ttk.Label(search_frame, text="Search:", font=("Helvetica", 11))
    search_label.pack(side=tk.LEFT, padx=5)
    
    search_entry = ttk.Entry(search_frame, font=("Helvetica", 11), width=40)
    search_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
    
    regex_var = tk.BooleanVar()
    regex_check = ttk.Checkbutton(search_frame, text="Use Regex", variable=regex_var)
    regex_check.pack(side=tk.LEFT, padx=5)
    
    def perform_search():
        global _search_text, _use_regex
        _search_text = search_entry.get()
        _use_regex = regex_var.get()
        refresh_treeview(treeview)
    
    def clear_search():
        global _search_text, _use_regex
        _search_text = ""
        _use_regex = False
        search_entry.delete(0, tk.END)
        regex_var.set(False)
        refresh_treeview(treeview)
    
    search_btn = ttk.Button(search_frame, text="Search", command=perform_search, bootstyle="primary")
    search_btn.pack(side=tk.LEFT, padx=5)
    
    clear_search_btn = ttk.Button(search_frame, text="Clear", command=clear_search, bootstyle="secondary")
    clear_search_btn.pack(side=tk.LEFT, padx=5)

    # Main content frame (Treeview + Details)
    main_frame = ttk.Frame(root)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)

    # Treeview frame
    tree_frame = ttk.Frame(main_frame)
    tree_frame.pack(fill=tk.BOTH, expand=True, side=tk.TOP)

    # Create Treeview
    treeview = ttk.Treeview(tree_frame, columns=("#", "Content", "Time"), show="headings", height=12)
    treeview.heading("#", text="序号")
    treeview.heading("Content", text="内容")
    treeview.heading("Time", text="时间")
    treeview.column("#", width=50, anchor=tk.CENTER)
    treeview.column("Content", width=400, anchor=tk.W)
    treeview.column("Time", width=150, anchor=tk.CENTER)
    treeview.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

    # Treeview scrollbar
    tree_scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=treeview.yview)
    tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
    treeview.configure(yscrollcommand=tree_scroll.set)

    # Details frame
    details_frame = ttk.Frame(main_frame)
    details_frame.pack(fill=tk.BOTH, expand=True, side=tk.TOP, pady=(10, 0))
    
    details_label = ttk.Label(details_frame, text="详细信息", font=("Helvetica", 12, "bold"))
    details_label.pack(anchor=tk.W)
    
    details_text = tk.Text(details_frame, font=("Consolas", 10), wrap=tk.WORD, height=10)
    details_text.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
    
    details_scroll = ttk.Scrollbar(details_frame, orient=tk.VERTICAL, command=details_text.yview)
    details_scroll.pack(side=tk.RIGHT, fill=tk.Y)
    details_text.configure(yscrollcommand=details_scroll.set)

    # Treeview bindings
    treeview.bind('<Double-1>', lambda event: on_double_click(event, treeview, details_text))
    treeview.bind('<<TreeviewSelect>>', lambda event: on_treeview_select(event, treeview, details_text))

    # Control buttons
    control_frame = ttk.Frame(root)
    control_frame.pack(pady=5)

    def toggle_button():
        enabled = toggle_auto_advance()
        toggle_advance_btn.config(
            text="Disable Auto-Advance" if enabled else "Enable Auto-Advance",
            bootstyle="success" if enabled else "danger"
        )
        refresh_treeview(treeview)  # Update display

    toggle_advance_btn = ttk.Button(control_frame, text="Enable Auto-Advance", 
                                  command=toggle_button, 
                                  bootstyle="danger")
    toggle_advance_btn.pack(side=tk.LEFT, padx=5)

    reset_btn = ttk.Button(control_frame, text="Reset to Newest", 
                         command=lambda: [reset_to_newest(), root.after(100, lambda: refresh_treeview(treeview))], 
                         bootstyle="warning")
    reset_btn.pack(side=tk.LEFT, padx=5)

    # New button to reset to start of sequence
    reset_sequence_btn = ttk.Button(control_frame, text="Reset to Start", 
                                  command=lambda: [reset_to_start_sequence(), root.after(100, lambda: refresh_treeview(treeview))], 
                                  bootstyle="info")
    reset_sequence_btn.pack(side=tk.LEFT, padx=5)

    # Standard buttons
    btn_frame = ttk.Frame(root)
    btn_frame.pack(pady=5)

    copy_btn = ttk.Button(btn_frame, text="Copy Selected", 
                        command=lambda: [copy_selected(treeview, details_text), root.after(100, lambda: refresh_treeview(treeview))], 
                        bootstyle="primary")
    copy_btn.pack(side=tk.LEFT, padx=5)

    clear_btn = ttk.Button(btn_frame, text="Clear History", 
                         command=lambda: clear_history(treeview, details_text), bootstyle="danger")
    clear_btn.pack(side=tk.LEFT, padx=5)

    quit_btn = ttk.Button(btn_frame, text="Quit", command=root.destroy, bootstyle="secondary")
    quit_btn.pack(side=tk.LEFT, padx=5)

    # Instructions
    instructions_frame = ttk.Frame(root)
    instructions_frame.pack(pady=10, fill=tk.X, padx=20)
    
    instructions_label = ttk.Label(instructions_frame, text="Instructions:", font=("Helvetica", 10, "bold"))
    instructions_label.pack(anchor=tk.W)
    
    instructions_text = "Copy multiple items → Enable Auto-Advance → Press Ctrl+V repeatedly to paste sequentially"
    info_label = ttk.Label(instructions_frame, text=instructions_text, font=("Helvetica", 9), foreground="gray")
    info_label.pack(anchor=tk.W, pady=2)

    # Start monitoring threads
    threading.Thread(target=monitor_clipboard, args=(treeview,), daemon=True).start()
    
    # Try to monitor paste events
    paste_monitoring = monitor_paste_events()
    if not paste_monitoring:
        pass  # No action needed if paste monitoring fails
        


    root.mainloop()

if __name__ == "__main__":
    main()