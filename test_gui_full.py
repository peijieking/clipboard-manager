import sys
sys.path.insert(0, '.')

print("=" * 60)
print("Full GUI Test - Will run for 3 seconds then exit")
print("=" * 60)

import threading
import time

# Start the GUI in a separate thread
def run_gui():
    import clipboard_gui
    # Modify main to auto-exit after 3 seconds
    original_main = clipboard_gui.main
    
    def test_main():
        import tkinter as tk
        import ttkbootstrap as ttk
        from ttkbootstrap.constants import VERTICAL
        
        app = ttk.Window(themename="darkly")
        app.title("剪切板历史管理器 - 测试模式")
        app.geometry("1000x700")
        
        app.attributes('-topmost', True)
        app.attributes('-alpha', 0.95)

        clipboard_gui.load_history_from_file()

        title_label = ttk.Label(app, text="剪切板历史管理器 (测试模式)", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        status_frame = ttk.Frame(app)
        status_frame.pack(pady=5, fill=tk.X, padx=10)
        
        status_label = ttk.Label(status_frame, text="自动粘贴: 关闭 | 测试模式", font=("Arial", 11), 
                                bootstyle="warning")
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
                                command=lambda: clipboard_gui.search_history(tree, search_var, use_regex_var))
        search_btn.pack(side=tk.LEFT, padx=5)
        
        clear_search_btn = ttk.Button(search_inner_frame, text="清除", bootstyle="secondary",
                                      command=lambda: [search_var.set(""), clipboard_gui.refresh_treeview(tree)])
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
        
        scrollbar = ttk.Scrollbar(tree_inner_frame, orient=VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        detail_frame = ttk.LabelFrame(app, text="详细内容")
        paned_window.add(detail_frame, weight=2)

        detail_inner_frame = ttk.Frame(detail_frame)
        detail_inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        detail_text = tk.Text(detail_inner_frame, font=("Consolas", 11), wrap=tk.WORD, bg="#2b2b2b", fg="white")
        detail_scrollbar = ttk.Scrollbar(detail_inner_frame, orient=VERTICAL, command=detail_text.yview)
        detail_text.configure(yscrollcommand=detail_scrollbar.set)
        
        detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        tree.bind('<<TreeviewSelect>>', lambda e: clipboard_gui.on_tree_select(e, tree, detail_text))
        tree.bind('<Double-1>', lambda e: clipboard_gui.on_double_click(e, tree))

        control_frame = ttk.Frame(app)
        control_frame.pack(pady=5)

        def toggle_button():
            enabled = clipboard_gui.toggle_auto_advance()
            if enabled:
                toggle_advance_btn.config(text="关闭自动粘贴", bootstyle="success")
                status_label.config(text="自动粘贴: 开启 | 测试模式", bootstyle="success")
            else:
                toggle_advance_btn.config(text="开启自动粘贴", bootstyle="danger")
                status_label.config(text="自动粘贴: 关闭 | 测试模式", bootstyle="danger")
            clipboard_gui.refresh_treeview(tree)

        toggle_advance_btn = ttk.Button(control_frame, text="开启自动粘贴", 
                                      command=toggle_button, bootstyle="danger")
        toggle_advance_btn.pack(side=tk.LEFT, padx=5)

        reset_newest_btn = ttk.Button(control_frame, text="重置到最新", 
                                     command=lambda: clipboard_gui.reset_to_newest(tree), bootstyle="warning")
        reset_newest_btn.pack(side=tk.LEFT, padx=5)

        reset_sequence_btn = ttk.Button(control_frame, text="重置到开始", 
                                      command=lambda: clipboard_gui.reset_to_start_sequence(tree), bootstyle="info")
        reset_sequence_btn.pack(side=tk.LEFT, padx=5)

        copy_btn = ttk.Button(control_frame, text="复制选中", 
                            command=lambda: clipboard_gui.copy_selected(tree), bootstyle="primary")
        copy_btn.pack(side=tk.LEFT, padx=5)

        clear_btn = ttk.Button(control_frame, text="清空历史", 
                             command=lambda: clipboard_gui.clear_history(tree, detail_text), bootstyle="danger")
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
            f"6. 历史自动保存到: {clipboard_gui.HISTORY_FILE}"
        ]
        
        for instruction in instructions:
            ttk.Label(instructions_inner_frame, text=instruction, font=("Arial", 9)).pack(anchor=tk.W)

        clipboard_gui.refresh_treeview(tree)

        # Start clipboard monitor thread
        threading.Thread(target=clipboard_gui.monitor_clipboard, args=(tree,), daemon=True).start()
        
        # Don't start keyboard monitor in test to avoid conflicts
        # paste_monitoring = clipboard_gui.monitor_paste_events()

        def update_status():
            status_text = f"自动粘贴: {'开启' if clipboard_gui.auto_advance_enabled else '关闭'} | 历史数量: {len(clipboard_gui.history_with_time)} | 测试模式"
            status_label.config(text=status_text)
            app.after(1000, update_status)
        
        update_status()

        # Auto-close after 3 seconds
        def auto_close():
            print("Auto-closing test window...")
            app.destroy()
        
        app.after(3000, auto_close)
        
        app.mainloop()
    
    test_main()

# Run the test
try:
    run_gui()
    print("\n✅ GUI test completed successfully!")
except Exception as e:
    print(f"\n❌ GUI test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)