# 剪贴板历史记录

=== 条目 1 ===
时间: 2026-02-26 00:18:44
内容:
# 剪贴板历史记录

内容:
# 剪贴板历史记录

内容:
使用什么方法使得多行文本在treeveiw里显示为一行，又在详细信息中显示为多行
---

=== 条目 2 ===
时间: 2026-02-26 00:19:08
内容:
内容:
内容:
pyperclip==1.8.2

ttkbootstrap==1.10.1

keyboard==0.13.5
---

=== 条目 3 ===
时间: 2026-02-26 00:19:37
内容:
内容:
内容:
rt re

import time

import threading

from collections import
---

=== 条目 4 ===
时间: 2026-02-26 00:19:43
内容:
内容:
内容:
矀ʒ
---

=== 条目 5 ===
时间: 2026-02-26 00:19:46
内容:
内容:
内容:
tstrap.constants import *

from ttkbootstrap.scrolled import ScrolledText

from ttkbootstrap.tooltip import ToolTip



HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clipboard_history.md")

MAX_HISTORY = 20
---

=== 条目 6 ===
时间: 2026-02-26 00:19:48
内容:
内容:
内容:
import tkinter as tk

import pyperclip



# Use OrderedDict to maintain order + uniqueness

MAX_HISTORY = 20

_auto_advancing = False  # New flag to prevent monitor interference during auto-advance

_last_auto_advance_text = ""  # Track what was last set by auto-advance

_paste_sequence_started = False  # Track if
---

=== 条目 7 ===
时间: 2026-02-26 00:20:32
内容:
内容:
内容:
_auto_advancing = False

_last_auto_advance_text = ""

_paste_sequence_started = False



def load_history_from_file():
---

=== 条目 8 ===
时间: 2026-02-26 00:20:39
内容:
内容:
内容:
g_back = False

current_index = 0

auto_advance_enabled = False
---

=== 条目 9 ===
时间: 2026-02-26 00:21:21
内容:
内容:
内容:
现在有一下问题，请帮我解决
新添加到剪切板里的数据反而序号是小的
新添加到剪切板里的数据，实现显示一直在读秒递增
点击treeview条目后，详细内容不能稳定显示，同时搜索后，搜索结果也不能稳定显示
---

=== 条目 10 ===
时间: 2026-02-26 00:24:21
内容:
内容:
Seed-Code-PrimeRL
---

=== 条目 11 ===
时间: 2026-02-26 00:24:31
内容:
内容:
import ttkbootstrap as ttk
---

=== 条目 12 ===
时间: 2026-02-26 00:24:39
内容:
内容:
history_metadata = {}

_clearing = False
---

=== 条目 13 ===
时间: 2026-02-26 00:26:30
内容:
内容:
_last_auto_advance_text = ""
---

=== 条目 14 ===
时间: 2026-02-26 00:28:34
内容:
_last_auto_advance_text = ""
---

=== 条目 15 ===
时间: 2026-02-26 00:28:42
内容:

class Chessman(object):
---

=== 条目 16 ===
时间: 2026-02-26 00:29:05
内容:
 in list_vs:
        for h in list_hs:
            list_points.append(Point(v, h))
---

