# Coop Free Phone & Video Calls (Standalone)

## Files Included
- `server.py`: Standalone Python HTTP + JSON signaling server and WebRTC voice/video call UI on `127.0.0.1:8790` (with isolated `calls.db` SQLite storage).
- `start_phone_video.sh`: Termux launcher script using `termux-wake-lock` and background logging to `logs/phone_video.log`.

## Quick Install & Launch in Termux
```bash
mkdir -p ~/coop/phone_video/logs
unzip -o coop_free_phone_video.zip -d ~/coop/phone_video
chmod +x ~/coop/phone_video/start_phone_video.sh
~/coop/phone_video/start_phone_video.sh
curl -s http://127.0.0.1:8790/health
```
