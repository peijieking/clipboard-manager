import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import pyperclip
import time
import threading
import re
from datetime import datetime

class ClipboardHistory:
    def __init__(self):
        self.history = []
        self.max_history = 50
        self.history_file = "clipboard_history.md"
        self._clearing = False
        self._copying_back = False
        self.load_history_from_file()
    
    def add_item(self, text):
        if not text or not text.strip():
            return
        
        existing_item = next((item for item in self.history if item['text'] == text), None)
        if existing_item:
            self.history.remove(existing_item)
        
        timestamp = datetime.now()
        item = {
            'text': text,
            'timestamp': timestamp,
            'formatted_time': timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }
        self.history.insert(0, item)
        
        while len(self.history) > self.max_history:
            self.history.pop()
        
        self.save_history_to_file()
    
    def remove_item(self, index):
        if 0 <= index < len(self.history):
            del self.history[index]
            self.save_history_to_file()
    
    def clear_all(self):
        self.history.clear()
        self.save_history_to_file()
    
    def search_items(self, keyword, use_regex=False):
        if not keyword:
            return self.history
        
        results = []
        try:
            for item in self.history:
                if use_regex:
                    if re.search(keyword, item['text'], re.IGNORECASE):
                        results.append(item)
                else:
                    if keyword.lower() in item['text'].lower():
                        results.append(item)
        except re.error as e:
            messagebox.showerror("正则表达式错误", f"正则表达式无效: {e}")
            return self.history
        
        return results
    
    def save_history_to_file(self):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                f.write(f"# 剪贴板历史记录\n\n")
                f.write(f"最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write(f"总记录数: {len(self.history)}\n\n")
                f.write("---\n\n")
                
                for i, item in enumerate(self.history, 1):
                    f.write(f"## #{i} - {item['formatted_time']}\n\n")
                    f.write(f"```\n")
                    f.write(f"{item['text']}\n")
                    f.write(f"```\n\n")
        except Exception as e:
            print(f"保存历史记录失败: {e}")
    
    def load_history_from_file(self):
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            code_blocks = re.findall(r'```\\n(.*?)\\n```', content, re.DOTALL)
            for text in code_blocks:
                if text and text.strip():
                    timestamp = datetime.now()
                    item = {
                        'text': text,
                        'timestamp': timestamp,
                        'formatted_time': timestamp.strftime('%Y-%m-%d %H:%M:%S')
                    }
                    self.history.append(item)
                    
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"加载历史记录失败: {e}")

class ClipboardManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("剪贴板历史管理器")
        self.root.geometry("1000x700")
        
        self.clipboard_history = ClipboardHistory()
        self.search_results = []
        self.search_active = False
        
        self.setup_ui()
        self.start_clipboard_monitor()
    
    def setup_ui(self):
        style = ttkb.Style()
        
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="📋 剪贴板历史管理器", 
                               font=('Microsoft YaHei', 16, 'bold'))
        title_label.pack()
        
        search_frame = ttk.LabelFrame(main_frame, text="搜索", padding="10")
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, 
                                font=('Microsoft YaHei', 11), width=50)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        search_entry.bind('<KeyRelease>', self.on_search_change)
        
        self.regex_var = tk.BooleanVar()
        regex_check = ttk.Checkbutton(search_frame, text="正则表达式", 
                                     variable=self.regex_var)
        regex_check.pack(side=tk.LEFT, padx=(0, 5))
        
        search_btn = ttk.Button(search_frame, text="搜索", 
                               command=self.perform_search, style='primary.TButton')
        search_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        clear_search_btn = ttk.Button(search_frame, text="清除", 
                                     command=self.clear_search)
        clear_search_btn.pack(side=tk.LEFT)
        
        tree_frame = ttk.LabelFrame(main_frame, text="剪贴板历史", padding="10")
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        columns = ('#', '内容', '时间')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', 
                                height=15)
        
        self.tree.heading('#', text='序号', anchor=tk.CENTER)
        self.tree.heading('内容', text='内容', anchor=tk.W)
        self.tree.heading('时间', text='时间', anchor=tk.CENTER)
        
        self.tree.column('#', width=60, anchor=tk.CENTER)
        self.tree.column('内容', width=500, anchor=tk.W)
        self.tree.column('时间', width=150, anchor=tk.CENTER)
        
        self.tree.tag_configure('even', background='#2c3e50')
        self.tree.tag_configure('odd', background='#34495e')
        self.tree.tag_configure('even', foreground='#ecf0f1')
        self.tree.tag_configure('odd', foreground='#ecf0f1')
        
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)
        self.tree.bind('<Double-1>', self.on_double_click)
        
        tree_scrollbar_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, 
                                        command=self.tree.yview)
        self.tree.configure(yscroll=tree_scrollbar_y.set)
        
        tree_scrollbar_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, 
                                        command=self.tree.xview)
        self.tree.configure(xscroll=tree_scrollbar_x.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        tree_scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        detail_frame = ttk.LabelFrame(main_frame, text="详细信息", padding="10")
        detail_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.detail_text = scrolledtext.ScrolledText(detail_frame, 
                                                     font=('Microsoft YaHei', 10),
                                                     wrap=tk.WORD,
                                                     height=10)
        self.detail_text.pack(fill=tk.BOTH, expand=True)
        self.detail_text.insert(tk.END, "选择一条记录查看详细信息...")
        self.detail_text.config(state=tk.DISABLED)
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        
        copy_btn = ttk.Button(button_frame, text="复制到剪贴板", 
                             command=self.copy_selected, style='success.TButton')
        copy_btn.pack(side=tk.LEFT, padx=5)
        
        delete_btn = ttk.Button(button_frame, text="删除选中", 
                               command=self.delete_selected, style='danger.TButton')
        delete_btn.pack(side=tk.LEFT, padx=5)
        
        clear_btn = ttk.Button(button_frame, text="清空历史", 
                              command=self.clear_history, style='warning.TButton')
        clear_btn.pack(side=tk.LEFT, padx=5)
        
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill=tk.X)
        
        self.stats_var = tk.StringVar(value=f"总计: {len(self.clipboard_history.history)} 条记录")
        stats_label = ttk.Label(stats_frame, textvariable=self.stats_var,
                               font=('Microsoft YaHei', 9))
        stats_label.pack(side=tk.LEFT)
    
    def on_search_change(self, event=None):
        keyword = self.search_var.get()
        if not keyword:
            self.clear_search()
        else:
            self.perform_search()
    
    def perform_search(self):
        keyword = self.search_var.get()
        if not keyword:
            return
        
        self.search_results = self.clipboard_history.search_items(keyword, self.regex_var.get())
        self.search_active = True
        self.update_treeview()
        
        if self.search_results:
            self.stats_var.set(f"搜索结果: {len(self.search_results)} 条记录")
        else:
            self.stats_var.set("未找到匹配的记录")
            messagebox.showinfo("搜索结果", "未找到匹配的记录")
    
    def clear_search(self):
        self.search_var.set("")
        self.search_active = False
        self.search_results = []
        self.update_treeview()
        self.stats_var.set(f"总计: {len(self.clipboard_history.history)} 条记录")
    
    def update_treeview(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        items = self.search_results if self.search_active else self.clipboard_history.history
        
        for i, item in enumerate(items, 1):
            display_text = item['text'].replace('\n', ' ').replace('\r', '')
            display_text = display_text[:80] + ("..." if len(display_text) > 80 else "")
            tag = 'even' if i % 2 == 0 else 'odd'
            self.tree.insert('', tk.END, values=(i, display_text, item['formatted_time']),
                            tags=(tag,))
    
    def on_tree_select(self, event=None):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            index = item['values'][0] - 1
            
            items = self.search_results if self.search_active else self.clipboard_history.history
            
            if 0 <= index < len(items):
                clipboard_item = items[index]
                self.show_detail(clipboard_item)
    
    def show_detail(self, item):
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete(1.0, tk.END)
        
        self.detail_text.insert(tk.END, f"时间: {item['formatted_time']}\n")
        self.detail_text.insert(tk.END, f"长度: {len(item['text'])} 字符\n")
        self.detail_text.insert(tk.END, "-" * 50 + "\n\n")
        self.detail_text.insert(tk.END, item['text'])
        
        self.detail_text.config(state=tk.DISABLED)
    
    def on_double_click(self, event=None):
        self.copy_selected()
    
    def copy_selected(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            index = item['values'][0] - 1
            
            items = self.search_results if self.search_active else self.clipboard_history.history
            
            if 0 <= index < len(items):
                text = items[index]['text']
                pyperclip.copy(text)
                messagebox.showinfo("成功", "已复制到剪贴板！")
    
    def delete_selected(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            index = item['values'][0] - 1
            
            if messagebox.askyesno("确认删除", "确定要删除这条记录吗？"):
                if self.search_active:
                    original_index = None
                    search_item = self.search_results[index]
                    for i, hist_item in enumerate(self.clipboard_history.history):
                        if hist_item['text'] == search_item['text']:
                            original_index = i
                            break
                    if original_index is not None:
                        self.clipboard_history.remove_item(original_index)
                        self.search_results.pop(index)
                else:
                    self.clipboard_history.remove_item(index)
                
                self.update_treeview()
                self.detail_text.config(state=tk.NORMAL)
                self.detail_text.delete(1.0, tk.END)
                self.detail_text.insert(tk.END, "选择一条记录查看详细信息...")
                self.detail_text.config(state=tk.DISABLED)
                self.stats_var.set(f"总计: {len(self.clipboard_history.history)} 条记录")
    
    def clear_history(self):
        if messagebox.askyesno("确认清空", "确定要清空所有历史记录吗？"):
            self.clipboard_history.clear_all()
            self.update_treeview()
            self.detail_text.config(state=tk.NORMAL)
            self.detail_text.delete(1.0, tk.END)
            self.detail_text.insert(tk.END, "选择一条记录查看详细信息...")
            self.detail_text.config(state=tk.DISABLED)
            self.stats_var.set("总计: 0 条记录")
    
    def start_clipboard_monitor(self):
        def monitor():
            last_clipboard = ""
            while True:
                try:
                    current_clipboard = pyperclip.paste()
                    if current_clipboard and current_clipboard != last_clipboard:
                        self.clipboard_history.add_item(current_clipboard)
                        last_clipboard = current_clipboard
                        self.root.after(0, self.update_treeview)
                        self.root.after(0, lambda: self.stats_var.set(
                            f"总计: {len(self.clipboard_history.history)} 条记录"))
                    time.sleep(0.5)
                except Exception as e:
                    print(f"剪贴板监控错误: {e}")
                    time.sleep(1)
        
        threading.Thread(target=monitor, daemon=True).start()

def main():
    root = ttkb.Window()
    root.style.theme_use('superhero')
    app = ClipboardManagerApp(root)
    app.update_treeview()
    root.mainloop()

if __name__ == "__main__":
    main()