# Test get_first_line function
def get_first_line(text, max_length=80):
    """Get first line of text, truncated to max_length"""
    if not text:
        return ""
    first_line = text.split('\n')[0].strip()
    if len(first_line) > max_length:
        return first_line[:max_length] + "..."
    return first_line

# Test with actual entry from file
with open('clipboard_history.md', 'r', encoding='utf-8') as f:
    content = f.read()

ENTRY_SEPARATOR = '=== CLIPBOARD ENTRY ==='
entries = content.split('\n' + ENTRY_SEPARATOR + '\n')

print("Testing each entry:")
newline = '\n'
for i, entry in enumerate(entries):
    if entry.strip():
        lines = entry.strip().split(newline)
        if len(lines) >= 2:
            time_line = lines[0].replace('**时间**: ', '').strip()
            full_content = newline.join(lines[1:])
            
            # Check if full_content starts with newlines
            print("\nEntry %d:" % i)
            print("  Full content repr: %s" % repr(full_content[:50]))
            parts = full_content.split(newline)[:3]
            print("  Split by newline: %s" % [repr(x) for x in parts])
            print("  First line before strip: %s" % repr(full_content.split(newline)[0]))
            print("  get_first_line result: %s" % repr(get_first_line(full_content)))
