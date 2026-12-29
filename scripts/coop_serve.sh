#!/data/data/com.termux/files/usr/bin/bash
echo 'Serving Coop at http://127.0.0.1:8080/coop_master.html (Ctrl+C to stop)'
python3 -m http.server 8080 --directory /data/data/com.termux/files/home/coop/out
