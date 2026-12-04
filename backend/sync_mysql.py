import os, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
exporter = os.path.join(here, "export_mysql.py")
sql_file = os.path.join(here, "krishiscan_mysql.sql")
mysql = os.environ.get("MYSQL_EXE", r"C:\xampp\mysql\bin\mysql.exe")

for path in (exporter, mysql):
    if not os.path.exists(path):
        raise SystemExit("File not found: " + path)

print("Auto sync started. Keep this window open. Press Ctrl+C to stop.")
last = None
try:
    while True:
        made = subprocess.run([sys.executable, exporter], capture_output=True, text=True)
        if made.returncode != 0:
            print("Export error:", made.stderr.strip())
        else:
            with open(sql_file, "rb") as f:
                data = f.read()
            if data != last:
                done = subprocess.run([mysql, "-u", "root", "--default-character-set=utf8mb4"],
                                      input=data, capture_output=True)
                if done.returncode == 0:
                    last = data
                    print(time.strftime("%H:%M:%S"), "phpMyAdmin updated")
                else:
                    print("MySQL error:", done.stderr.decode(errors="replace").strip())
        time.sleep(5)
except KeyboardInterrupt:
    print("Stopped.")
