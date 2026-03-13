import os
ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='
HISTORY_FILE = 'clipboard_history.md'

def load_history_from_file():
    """从文件加载剪切板历史"""
    history_with_time = []
    history = {}
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                entries = content.split(f"\n{ENTRY_SEPARATOR}\n")
                print(f"Split into {len(entries)} entries")
                # 文件中是旧的在前，新的在后，需要反转
                temp_entries = []
                for entry in entries:
                    if entry.strip():
                        lines = entry.strip().split('\n')
                        print(f"  Entry lines: {len(lines)}")
                        if len(lines) >= 2:
                            time_line = lines[0].replace('**时间**: ', '').strip()
                            full_content = '\n'.join(lines[1:])
                            print(f"    Time: {time_line}, Content length: {len(full_content)}")
                            if full_content:
                                temp_entries.append({
                                    'content': full_content.split('\n')[0].strip(),
                                    'time': time_line,
                                    'full_content': full_content
                                })
                                history[full_content] = True
                # 反转使最新的在前面
                history_with_time = list(reversed(temp_entries))
            print(f"Loaded {len(history_with_time)} entries from file")
            return history_with_time
        except Exception as e:
            print(f"Error loading history: {e}")
            import traceback
            traceback.print_exc()
    return []

result = load_history_from_file()
print(f"\nFinal result: {len(result)} entries")
for i, item in enumerate(result):
    print(f"  {i}: {item['content'][:50]}")
