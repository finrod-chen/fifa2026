import re, json
with open('D:/BLOG/fifa2026/matches-block.txt', 'r', encoding='utf-8') as f:
    src = f.read()

lines = src.split('\n')
out_lines = []
for line in lines:
    if not line.lstrip().startswith('{'):
        out_lines.append(line)
        continue
    indent = line[:len(line) - len(line.lstrip())]
    rest = line.lstrip()[1:]  # strip leading {
    fixed, depth, j, buf = [], 1, 0, []
    while j < len(rest):
        c = rest[j]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
        elif c == "'":
            end = j + 1
            while end < len(rest):
                if rest[end] == '\\' and end + 1 < len(rest):
                    end += 2; continue
                if rest[end] == "'":
                    break
                end += 1
            # convert single-quoted JS string to JSON string
            inner = rest[j+1:end]
            inner = inner.replace('\\', '\\\\').replace('"', '\\"')
            buf.append('"' + inner + '"')
            j = end + 1
            continue
        elif c == '"':
            end = j + 1
            while end < len(rest):
                if rest[end] == '\\' and end + 1 < len(rest):
                    end += 2; continue
                if rest[end] == '"':
                    break
                end += 1
            for k in range(j, end+1):
                buf.append(rest[k])
            j = end + 1
            continue
        if depth == 1 and (c.isalpha() or c == '_'):
            k = j
            while k < len(rest) and (rest[k].isalnum() or rest[k] == '_'):
                k += 1
            if k < len(rest) and rest[k] == ':':
                buf.append('"' + rest[j:k] + '"')
                j = k
                continue
        buf.append(c)
        j += 1
    out_lines.append(indent + '{' + ''.join(buf))

text = '\n'.join(out_lines)
text = re.sub(r',\s*\]', ']', text)
text = re.sub(r',(\s*\})', r'\1', text)

try:
    data = json.loads(text)
    print('OK:', len(data), 'matches')
    with open('D:/BLOG/fifa2026/dist/matches.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print('saved dist/matches.json')
    from collections import Counter
    print('phases:', dict(Counter(m['phase'] for m in data)))
except json.JSONDecodeError as e:
    print('JSON error:', e)
    print('context:', text[max(0,e.pos-50):e.pos+50].replace('\n','\\n'))
