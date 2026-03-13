import os

HISTORY_FILE = 'clipboard_history.md'
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='

def get_first_line(text, max_length=80):
    if not text:
        return ''
    first_line = text.split('\n')[0].strip()
    if len(first_line) > max_length:
        return first_line[:max_length] + '...'
    return first_line

# 检查文件是否有BOM或其他特殊编码
with open(HISTORY_FILE, 'rb') as f:
    raw = f.read()
    print(f"File starts with: {raw[:20]}")
    if raw.startswith(b'\xef\xbb\xbf'):
        print("WARNING: UTF-8 BOM detected!")

# 检查每一行的特殊字符
with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
    content = f.read()
    print(f"\nContent length: {len(content)}")
    print(f"First 200 chars: {repr(content[:200])}")
    
    # 检查不可见字符
    for i, ch in enumerate(content[:200]):
        if ord(ch) < 32 and ch not in '\n\r\t':
            print(f"Special char at {i}: ord={ord(ch)}, repr={repr(ch)}")

entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
print(f"\nNumber of entries: {len(entries)}")

for i, entry in enumerate(entries):
    print(f"\n=== Entry {i} ===")
    lines = entry.strip().split('\n')
    print(f"Number of lines: {len(lines)}")
    for j, line in enumerate(lines):
        print(f"  Line {j}: len={len(line)}, repr={repr(line[:50])}")
        # 检查行首/行尾的特殊字符
        if line:
            first_char = line[0]
            last_char = line[-1]
            if ord(first_char) < 32:
                print(f"    WARNING: First char is control: ord={ord(first_char)}")
            if ord(last_char) < 32:
                print(f"    WARNING: Last char is control: ord={ord(last_char)}")

# 检查是否有全角空格或其他特殊空白字符
print("\n=== 检查特殊空白字符 ===")
test_str = "用于测试详细内容"
print(f"测试字符串: {repr(test_str)}")
print(f"每个字符的ord: {[ord(c) for c in test_str]}")
