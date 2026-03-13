import tkinter as tk
import ttkbootstrap as ttk
import os
from collections import OrderedDict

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
            print(f"Loaded {len(history_with_time)} entries")
        except Exception as e:
            print(f"Error loading history: {e}")

load_history_from_file()

app = ttk.Window(themename="darkly")
app.title("Test")
app.geometry("800x400")

columns = ('序号', '内容', '时间')
tree = ttk.Treeview(app, columns=columns, show='headings', bootstyle="info")

tree.heading('序号', text='序号')
tree.heading('内容', text='内容')
tree.heading('时间', text='时间')

tree.column('序号', width=60, anchor=tk.CENTER)
tree.column('内容', width=500)
tree.column('时间', width=150, anchor=tk.CENTER)

for idx, item in enumerate(history_with_time):
    print(f"Inserting {idx}: content=[{item['content']}]")
    tree.insert('', 'end', values=(idx + 1, item['content'], item['time']), iid=str(idx))

tree.pack(fill=tk.BOTH, expand=True)

def on_select(event):
    selection = tree.selection()
    if selection:
        idx = int(selection[0])
        item = history_with_time[idx]
        print(f"\nSelected item {idx}:")
        print(f"  content: [{item['content']}]")
        print(f"  full_content first line: [{item['full_content'].split(chr(10))[0]}]")
        print(f"  full_content has {len(item['full_content'].split(chr(10)))} lines")

tree.bind('<<TreeviewSelect>>', on_select)

app.after(2000, app.destroy)
app.mainloop()
