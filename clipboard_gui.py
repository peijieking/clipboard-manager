import tkinter as tk
from tkinter import ttk
import pyperclip
import time
import threading
import re
import os
from datetime import datetime
from collections import OrderedDict
import keyboard
import ttkbootstrap as tb
from ttkbootstrap.constants import *

# 剪切板历史数据存储
class ClipboardItem:
    def __init__(self, content, timestamp=None):
        self.content = content
        self.timestamp = timestamp or datetime.now()
        self.id = id(self)
    
    def get_time_str(self):
        return self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    
    def get_preview(self, max_length=50):
        """获取内容预览"""
        preview = self.content.replace('\n', ' ').replace('\r', '')
        if len(preview) > max_length:
            return preview[:max_length] + "..."
        return preview

# 全局变量
history = OrderedDict()  # 使用content作为key，ClipboardItem作为value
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

class ClipboardManager:
    def __init__(self, root):
        self.root = root
        self.root.title("剪切板历史管理器")
        self.root.geometry("900x700")
        self.root.attributes('-topmost', True)
        
        # 设置主题
        self.style = tb.Style(theme="cosmo")
        
        # 记录当前选中的内容，用于保持选择稳定
        self.selected_content = None
        
        # 加载历史记录
        self.load_history()
        
        self.setup_ui()
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self.monitor_clipboard, daemon=True)
        self.monitor_thread.start()
        
        # 尝试监控粘贴事件
        self.setup_paste_monitoring()
        
        # 定期更新状态（只更新标签，不更新选择）
        self.update_status()
    
    def setup_ui(self):
        """设置用户界面"""
        # 主容器
        main_frame = tb.Frame(self.root, padding=10)
        main_frame.pack(fill=BOTH, expand=True)
        
        # 标题
        title_label = tb.Label(main_frame, text="剪切板历史管理器", 
                              font=("Microsoft YaHei", 16, "bold"))
        title_label.pack(pady=(0, 10))
        
        # 状态栏
        self.status_label = tb.Label(main_frame, text="Auto-Advance: OFF", 
                                    font=("Microsoft YaHei", 10), 
                                    bootstyle="danger")
        self.status_label.pack(pady=(0, 10))
        
        # 搜索框
        search_frame = tb.Frame(main_frame)
        search_frame.pack(fill=X, pady=(0, 10))
        
        tb.Label(search_frame, text="搜索:", font=("Microsoft YaHei", 10)).pack(side=LEFT, padx=(0, 5))
        
        self.search_var = tk.StringVar()
        self.search_var.trace('w', self.on_search_change)
        self.search_entry = tb.Entry(search_frame, textvariable=self.search_var, font=("Microsoft YaHei", 10))
        self.search_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        
        self.regex_var = tk.BooleanVar()
        self.regex_check = tb.Checkbutton(search_frame, text="正则表达式", 
                                         variable=self.regex_var,
                                         command=self.on_search_change,
                                         bootstyle="primary-round-toggle")
        self.regex_check.pack(side=LEFT, padx=(0, 5))
        
        self.clear_search_btn = tb.Button(search_frame, text="清除", 
                                         command=self.clear_search,
                                         bootstyle="secondary", width=8)
        self.clear_search_btn.pack(side=LEFT)
        
        # 内容区域（左右分割）
        content_frame = tb.Frame(main_frame)
        content_frame.pack(fill=BOTH, expand=True, pady=(0, 10))
        
        # 左侧：Treeview列表
        left_frame = tb.Frame(content_frame)
        left_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 5))
        
        # Treeview
        columns = ("序号", "内容", "时间")
        self.tree = tb.Treeview(left_frame, columns=columns, show="headings", height=15)
        
        self.tree.heading("序号", text="序号")
        self.tree.heading("内容", text="内容")
        self.tree.heading("时间", text="时间")
        
        self.tree.column("序号", width=50, anchor=CENTER)
        self.tree.column("内容", width=400, anchor=W)
        self.tree.column("时间", width=150, anchor=CENTER)
        
        # 滚动条
        vsb = tb.Scrollbar(left_frame, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        vsb.pack(side=RIGHT, fill=Y)
        
        # 绑定选择事件
        self.tree.bind('<<TreeviewSelect>>', self.on_item_select)
        self.tree.bind('<Double-1>', self.on_double_click)
        
        # 右侧：详细信息
        right_frame = tb.LabelFrame(content_frame, text="详细信息", padding=10)
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(5, 0))
        
        self.detail_text = tk.Text(right_frame, wrap=WORD, font=("Microsoft YaHei", 10),
                                   padx=5, pady=5, height=15)
        self.detail_text.pack(fill=BOTH, expand=True)
        
        detail_scroll = tb.Scrollbar(right_frame, orient=VERTICAL, command=self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=detail_scroll.set)
        detail_scroll.pack(side=RIGHT, fill=Y)
        
        # 详细信息标签
        self.detail_info_label = tb.Label(right_frame, text="", font=("Microsoft YaHei", 9), 
                                         bootstyle="secondary")
        self.detail_info_label.pack(pady=(5, 0), anchor=W)
        
        # 控制按钮区域
        control_frame = tb.Frame(main_frame)
        control_frame.pack(fill=X, pady=(0, 10))
        
        # 自动前进控制
        self.toggle_advance_btn = tb.Button(control_frame, 
                                           text="启用 Auto-Advance", 
                                           command=self.toggle_auto_advance,
                                           bootstyle="success", width=20)
        self.toggle_advance_btn.pack(side=LEFT, padx=(0, 5))
        
        tb.Button(control_frame, text="重置到最新", 
                 command=self.reset_to_newest,
                 bootstyle="warning", width=15).pack(side=LEFT, padx=5)
        
        tb.Button(control_frame, text="重置到开始", 
                 command=self.reset_to_start_sequence,
                 bootstyle="info", width=15).pack(side=LEFT, padx=5)
        
        # 右侧按钮
        btn_frame = tb.Frame(main_frame)
        btn_frame.pack(fill=X)
        
        tb.Button(btn_frame, text="复制选中项", 
                 command=self.copy_selected,
                 bootstyle="primary", width=15).pack(side=LEFT, padx=(0, 5))
        
        tb.Button(btn_frame, text="清除历史", 
                 command=self.clear_history,
                 bootstyle="danger", width=15).pack(side=LEFT, padx=5)
        
        tb.Button(btn_frame, text="立即保存", 
                 command=self.save_history,
                 bootstyle="success", width=15).pack(side=LEFT, padx=5)
        
        tb.Button(btn_frame, text="退出", 
                 command=self.root.destroy,
                 bootstyle="secondary", width=10).pack(side=RIGHT, padx=5)
        
        # 说明文字
        instructions = [
            "使用说明: 复制内容自动记录 | 单击查看详情 | 双击复制 | 支持搜索和正则表达式"
        ]
        for instruction in instructions:
            tb.Label(main_frame, text=instruction, font=("Microsoft YaHei", 9), 
                    bootstyle="secondary").pack(pady=(5, 0))
        
        # 初始刷新
        self.refresh_treeview()
    
    def monitor_clipboard(self):
        """后台线程：监控剪切板变化"""
        global _clearing, _copying_back, last_clipboard_change_time, _auto_advancing, _last_auto_advance_text
        
        last_clipboard_content = None  # 记录上次处理的内容
        
        while True:
            try:
                text = pyperclip.paste()
                current_time = time.time()
                
                if text and text.strip() and not _clearing and not _copying_back and not _auto_advancing:
                    
                    # 检查是否是自动前进设置的文本的回声
                    if text == _last_auto_advance_text and current_time - last_clipboard_change_time < 3.0:
                        time.sleep(0.5)
                        continue
                    
                    # 检查是否是粘贴现有历史项
                    if (auto_advance_enabled and 
                        text in history and 
                        current_time - last_clipboard_change_time < 2.0):
                        time.sleep(0.5)
                        continue
                    
                    # 如果内容与上次处理的相同，跳过（防止重复更新时间）
                    if text == last_clipboard_content:
                        time.sleep(0.5)
                        continue
                    
                    # 如果已存在，移动到末尾（最新）但不更新时间戳
                    if text in history:
                        item = history.pop(text)
                        # 不更新时间戳，保持原始时间
                    else:
                        item = ClipboardItem(text)
                        print(f"添加到历史: {text[:30]}...")
                    
                    # 添加到末尾
                    history[text] = item
                    last_clipboard_content = text  # 记录上次处理的内容
                    last_clipboard_change_time = current_time
                    
                    # 限制历史数量
                    while len(history) > MAX_HISTORY:
                        history.popitem(last=False)
                    
                    # 重置状态
                    global current_index, _paste_sequence_started
                    current_index = 0
                    _paste_sequence_started = False
                    _last_auto_advance_text = ""
                    
                    # 刷新GUI并保存
                    self.root.after(0, self.refresh_treeview)
                    self.root.after(0, self.save_history)
                    
            except Exception as e:
                print(f"剪切板错误: {e}")
            time.sleep(0.5)
    
    def setup_paste_monitoring(self):
        """设置粘贴事件监控"""
        try:
            keyboard.add_hotkey("ctrl+v", self.on_paste, suppress=False)
            print("粘贴监控已启用 - Ctrl+V 将自动前进!")
        except Exception as e:
            print(f"无法监控粘贴事件: {e}")
    
    def on_paste(self):
        """处理粘贴事件"""
        if auto_advance_enabled and history:
            self.advance_to_next_item()
    
    def advance_to_next_item(self):
        """自动前进到下一个项目"""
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
        
        # 延迟后重新启用监控
        def re_enable():
            global _copying_back, _auto_advancing
            time.sleep(1.2)
            _copying_back = False
            _auto_advancing = False
        
        threading.Thread(target=re_enable, daemon=True).start()
    
    def refresh_treeview(self):
        """刷新Treeview显示"""
        # 保存当前选中的内容
        current_selection = self.tree.selection()
        selected_content = None
        if current_selection:
            tags = self.tree.item(current_selection[0], "tags")
            if tags:
                selected_content = tags[0]
        
        # 如果没有当前选择，使用之前保存的
        if not selected_content and self.selected_content:
            selected_content = self.selected_content
        
        # 清除现有内容
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 获取搜索关键词
        search_text = self.search_var.get().strip()
        use_regex = self.regex_var.get()
        
        items_list = list(history.items())
        
        # 过滤
        if search_text:
            filtered_items = []
            for content, item in items_list:
                try:
                    if use_regex:
                        if re.search(search_text, content, re.IGNORECASE):
                            filtered_items.append((content, item))
                    else:
                        if search_text.lower() in content.lower():
                            filtered_items.append((content, item))
                except re.error:
                    # 正则表达式错误，忽略
                    pass
            items_list = filtered_items
        
        # 反转显示（最新的在前），但序号应该从大到小
        # 原始顺序： oldest -> newest (index 0 -> n)
        # 显示顺序： newest -> oldest (index n -> 0)
        # 序号应该是： newest对应最大序号
        total_items = len(items_list)
        items_list = list(reversed(items_list))
        
        # 插入到Treeview
        new_selection = None
        for display_idx, (content, item) in enumerate(items_list):
            # 序号计算：最新的应该是最大的序号
            # display_idx=0 是最新的，对应序号应该是 total_items
            # display_idx=n 是最旧的，对应序号应该是 1
            seq_num = total_items - display_idx
            
            preview = item.get_preview(50)
            time_str = item.get_time_str()
            
            # 高亮当前活动项
            actual_item_index = display_idx  # 在反转后的列表中，display_idx就是实际索引
            if actual_item_index == current_index and auto_advance_enabled:
                preview = f">> {preview}"
            
            tree_item = self.tree.insert("", END, values=(seq_num, preview, time_str), tags=(content,))
            
            # 如果这是之前选中的内容，记录它
            if content == selected_content:
                new_selection = tree_item
        
        # 恢复选中状态（如果有）
        if new_selection:
            self.tree.selection_set(new_selection)
            self.tree.see(new_selection)
    
    def on_item_select(self, event):
        """当选择Treeview项目时显示详细信息"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = selection[0]
        values = self.tree.item(item, "values")
        tags = self.tree.item(item, "tags")
        
        if tags:
            content = tags[0]
            self.selected_content = content  # 保存选中的内容
            self.show_detail(content, values[2] if len(values) > 2 else "")
    
    def show_detail(self, content, time_str):
        """在详细信息区域显示内容"""
        self.detail_text.delete(1.0, END)
        self.detail_text.insert(END, content)
        
        # 更新信息标签
        char_count = len(content)
        line_count = content.count('\n') + 1
        info_text = f"字符数: {char_count} | 行数: {line_count} | 时间: {time_str}"
        self.detail_info_label.config(text=info_text)
    
    def on_double_click(self, event):
        """双击复制选中项"""
        selection = self.tree.selection()
        if selection:
            self.copy_selected()
    
    def copy_selected(self):
        """复制选中项到剪切板"""
        global _copying_back, current_index, last_clipboard_change_time, _auto_advancing, _paste_sequence_started
        
        selection = self.tree.selection()
        if not selection:
            return
        
        item = selection[0]
        tags = self.tree.item(item, "tags")
        
        if tags:
            content = tags[0]
            
            # 更新当前索引
            items_list = list(history.keys())
            try:
                actual_index = items_list.index(content)
                current_index = actual_index
                _paste_sequence_started = False
            except ValueError:
                pass
            
            _copying_back = True
            _auto_advancing = True
            last_clipboard_change_time = time.time()
            pyperclip.copy(content)
            
            # 显示提示
            self.show_toast(f"已复制: {content[:30]}...")
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            self.refresh_treeview()
    
    def show_toast(self, message):
        """显示临时提示"""
        toast = tb.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes('-topmost', True)
        
        label = tb.Label(toast, text=message, padding=10, bootstyle="inverse-primary")
        label.pack()
        
        # 居中显示
        toast.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - toast.winfo_width()) // 2
        y = self.root.winfo_y() + 50
        toast.geometry(f"+{x}+{y}")
        
        # 2秒后关闭
        toast.after(2000, toast.destroy)
    
    def on_search_change(self, *args):
        """搜索内容变化时刷新"""
        self.refresh_treeview()
    
    def clear_search(self):
        """清除搜索"""
        self.search_var.set("")
        self.refresh_treeview()
    
    def toggle_auto_advance(self):
        """切换自动前进模式"""
        global auto_advance_enabled, _paste_sequence_started
        auto_advance_enabled = not auto_advance_enabled
        _paste_sequence_started = False
        
        if auto_advance_enabled:
            print("自动前进已启用!")
        else:
            print("自动前进已禁用")
        
        self.update_status_display()
        self.refresh_treeview()
    
    def update_status_display(self):
        """更新状态显示"""
        if auto_advance_enabled:
            self.status_label.config(text="Auto-Advance: ON", bootstyle="success")
            self.toggle_advance_btn.config(text="禁用 Auto-Advance", bootstyle="danger")
        else:
            self.status_label.config(text="Auto-Advance: OFF", bootstyle="danger")
            self.toggle_advance_btn.config(text="启用 Auto-Advance", bootstyle="success")
    
    def update_status(self):
        """定期更新状态 - 只更新标签，不更新treeview选择"""
        self.update_status_display()
        self.root.after(1000, self.update_status)
    
    def reset_to_newest(self):
        """重置到最新项"""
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
            
            self.show_toast(f"已重置到最新: {newest_item[:30]}...")
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            self.refresh_treeview()
    
    def reset_to_start_sequence(self):
        """重置到序列开始"""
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
            
            self.show_toast(f"已重置到开始: {oldest_item[:30]}...")
            
            def re_enable():
                global _copying_back, _auto_advancing
                time.sleep(1.0)
                _copying_back = False
                _auto_advancing = False
            
            threading.Thread(target=re_enable, daemon=True).start()
            self.refresh_treeview()
    
    def clear_history(self):
        """清除历史记录"""
        global history, _clearing, current_index, _paste_sequence_started
        _clearing = True
        history.clear()
        current_index = 0
        _paste_sequence_started = False
        self.selected_content = None
        pyperclip.copy("")
        
        self.detail_text.delete(1.0, END)
        self.detail_info_label.config(text="")
        
        self.refresh_treeview()
        self.save_history()
        
        time.sleep(0.6)
        _clearing = False
        
        self.show_toast("历史记录已清除")
    
    def save_history(self):
        """保存历史记录到文件"""
        try:
            with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
                f.write("# 剪切板历史记录\n\n")
                f.write(f"> 最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")
                
                for idx, (content, item) in enumerate(reversed(list(history.items())), 1):
                    f.write(f"## {idx}. [{item.get_time_str()}]\n\n")
                    f.write(f"```\n{content}\n```\n\n")
                    f.write("---\n\n")
            
            print(f"历史记录已保存到 {HISTORY_FILE}")
        except Exception as e:
            print(f"保存历史记录失败: {e}")
    
    def load_history(self):
        """从历史文件加载（可选）"""
        global history
        if not os.path.exists(HISTORY_FILE):
            return
        
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析历史记录（简单解析）
            import re as re_module
            pattern = r'## \d+\. \[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]\n\n```\n(.*?)\n```'
            matches = re_module.findall(pattern, content, re_module.DOTALL)
            
            # 按时间顺序添加到history（最早的在前）
            for time_str, text in reversed(matches):
                try:
                    timestamp = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
                    if text not in history:
                        history[text] = ClipboardItem(text, timestamp)
                except:
                    pass
            
            print(f"已加载 {len(history)} 条历史记录")
        except Exception as e:
            print(f"加载历史记录失败: {e}")

def main():
    root = tb.Window(themename="cosmo")
    app = ClipboardManager(root)
    root.mainloop()

if __name__ == "__main__":
    main()
