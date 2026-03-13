import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import os
from collections import OrderedDict
import re

history = OrderedDict()
history_with_time = []
HISTORY_FILE = 'clipboard_history.md'
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='

def get_first_line(text, max_length=80):
    if not text:
        return ""
    first_line = text.split('\n')[0].strip()
    if len(first_line) > max_length:
        return first_line[:max_length] + "..."
    return first_line

def load_history_from_file():
    global history_with_time, history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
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
                history_with_time = list(reversed(temp_entries))
            print(f"Loaded {len(history_with_time)} entries from file")
        except Exception as e:
            print(f"Error loading history: {e}")

load_history_from_file()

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
    
    print("\n=== Inserting into treeview ===")
    for display_idx, (original_idx, item) in enumerate(items_to_show):
        print(f"  display={display_idx+1}, original_iid={original_idx}, content=[{item['content']}]")
        tree.insert('', 'end', values=(display_idx + 1, item['content'], item['time']), iid=str(original_idx))

def on_tree_select(event, tree, detail_text):
    """Handle treeview selection to show details"""
    try:
        selection = tree.selection()
        print(f"\nSelection event! selection={selection}")
        if selection:
            idx = int(selection[0])
            print(f"  idx={idx}")
            if 0 <= idx < len(history_with_time):
                selected_item = history_with_time[idx]
                print(f"  Selected item: content=[{selected_item['content']}]")
                print(f"  Full content: {repr(selected_item['full_content'][:100])}")
                
                # Get display index
                display_idx = 1
                for child in tree.get_children():
                    if child == selection[0]:
                        break
                    display_idx += 1
                print(f"  Display index: {display_idx}")
                
                detail_text.delete('1.0', tk.END)
                
                # Add header with index and time
                header = f"{'='*60}\n"
                header += f" 序号: {display_idx}  |  时间: {selected_item['time']}\n"
                header += f"{'='*60}\n\n"
                
                detail_text.insert('1.0', header + selected_item['full_content'])
            else:
                print(f"  idx {idx} out of range!")
    except Exception as e:
        print(f"Selection error: {e}")
        import traceback
        traceback.print_exc()

app = ttk.Window(themename="darkly")
app.title("Test Treeview")
app.geometry("1000x700")

# Tree frame
tree_frame = ttk.LabelFrame(app, text="剪切板历史")
tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

columns = ('序号', '内容', '时间')
tree = ttk.Treeview(tree_frame, columns=columns, show='headings', bootstyle="info")

tree.heading('序号', text='序号')
tree.heading('内容', text='内容')
tree.heading('时间', text='时间')

tree.column('序号', width=60, anchor=tk.CENTER)
tree.column('内容', width=600)
tree.column('时间', width=150, anchor=tk.CENTER)

scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)

tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

# Detail frame
detail_frame = ttk.LabelFrame(app, text="详细内容")
detail_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

detail_text = tk.Text(detail_frame, font=("Consolas", 11), wrap=tk.WORD, bg="#2b2b2b", fg="white")
detail_scrollbar = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=detail_text.yview)
detail_text.configure(yscrollcommand=detail_scrollbar.set)

detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

tree.bind('<<TreeviewSelect>>', lambda e: on_tree_select(e, tree, detail_text))

refresh_treeview(tree)

# Print all tree items
print("\n=== Treeview children ===")
for child in tree.get_children():
    values = tree.item(child, 'values')
    print(f"  iid={child}: values={values}")

app.after(10000, app.destroy)
app.mainloop()
