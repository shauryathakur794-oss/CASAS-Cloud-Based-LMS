import re

with open("app.py", "r") as f:
    lines = f.readlines()

output = []
count = 0
skip = False

for line in lines:
    if re.match(r'@app\.route\("/admin/student-performance"\)', line):
        count += 1
        if count > 1:
            skip = True
            continue

    if skip:
        if re.match(r'@app\.route\(', line):
            skip = False
            output.append(line)
        continue

    output.append(line)

with open("app.py", "w") as f:
    f.writelines(output)

print("Student performance routes found:", count)
print("Duplicate routes removed:", count - 1)
