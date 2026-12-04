import os, sqlite3

here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, "krishiscan.db")
out = os.path.join(here, "krishiscan_mysql.sql")
if not os.path.exists(src):
    raise SystemExit("krishiscan.db not found. Put this script in the backend folder.")

def value(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'"

lines = [
    "CREATE DATABASE IF NOT EXISTS krishiscan CHARACTER SET utf8mb4;",
    "USE krishiscan;",
    "SET NAMES utf8mb4;",
    "DROP TABLE IF EXISTS profiles;",
    """CREATE TABLE profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(255) NOT NULL,
  phone VARCHAR(30) NOT NULL UNIQUE,
  email VARCHAR(255),
  district VARCHAR(100) NOT NULL,
  upazila VARCHAR(100),
  village VARCHAR(100),
  crops TEXT,
  farm_size DOUBLE,
  language VARCHAR(10) NOT NULL DEFAULT 'bn',
  created_at VARCHAR(40) NOT NULL,
  updated_at VARCHAR(40) NOT NULL
) CHARACTER SET utf8mb4;""",
]
cols = "id,full_name,phone,email,district,upazila,village,crops,farm_size,language,created_at,updated_at"
con = sqlite3.connect(src)
rows = con.execute(f"SELECT {cols} FROM profiles").fetchall()
con.close()
for r in rows:
    lines.append(f"INSERT INTO profiles ({cols}) VALUES ({','.join(map(value, r))});")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"Done: {len(rows)} profile(s) written to {out}")
