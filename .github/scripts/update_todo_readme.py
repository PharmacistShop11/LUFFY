import re
import subprocess
from pathlib import Path


readme_path = Path("README.md")
text = readme_path.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)

title = "### 📝 Complete TODO List"
title_index = next(i for i, line in enumerate(lines) if line.strip() == title)
heading_index = next(
    i for i in range(title_index + 1, len(lines)) if lines[i].startswith("## ")
)

entry_re = re.compile(
    r"^- \[ \] \*\*(?P<path>.+):(?P<line>\d+)\*\* - (?P<message>.*?)\s*$"
)
todo_re = re.compile(r"#\s*TODO\b\s*:?\s*(.*)$", re.IGNORECASE)

records = []
entry_indices = []
for i in range(title_index + 1, heading_index):
    match = entry_re.match(lines[i])
    if match:
        entry_indices.append(i)
        records.append(
            {
                "path": match.group("path"),
                "line": int(match.group("line")),
                "message": match.group("message"),
            }
        )

if not entry_indices:
    raise RuntimeError("No existing TODO entries were found in README.md")

first_entry = min(entry_indices)
last_entry = max(entry_indices)
for i in range(first_entry, last_entry + 1):
    if not entry_re.match(lines[i]):
        raise RuntimeError(f"Unexpected non-entry line in TODO block: {lines[i]!r}")

changed_output = subprocess.check_output(
    ["git", "diff", "--name-only", "origin/main...HEAD", "--", "*.py"],
    text=True,
)
changed_files = [path for path in changed_output.splitlines() if path.endswith(".py")]
print("Changed Python files main...HEAD:", changed_files)


def extract_todos(path):
    result = []
    source_lines = Path(path).read_text(encoding="utf-8").splitlines()
    for line_number, line in enumerate(source_lines, 1):
        match = todo_re.search(line)
        if match:
            message = match.group(1).strip()
            result.append(
                {
                    "path": path,
                    "line": line_number,
                    "message": message,
                }
            )
    return result


changed_set = set(changed_files)
records = [record for record in records if record["path"] not in changed_set]

for path in changed_files:
    current_todos = extract_todos(path)
    print(f"{path}: {len(current_todos)} current TODO marker(s)")
    for todo in current_todos:
        print(f"  {todo['line']}: {todo['message']}")
    records.extend(current_todos)

records.sort(key=lambda record: (record["path"], record["line"]))

new_entries = [
    f"- [ ] **{record['path']}:{record['line']}** - {record['message']}\n"
    for record in records
]
new_lines = lines[:first_entry] + new_entries + lines[last_entry + 1 :]
new_text = "".join(new_lines)

if new_text != text:
    readme_path.write_text(new_text, encoding="utf-8")
    print(f"README.md updated: {len(records)} total entries")
else:
    print("README.md already matches the extracted TODO state")
