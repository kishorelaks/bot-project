#!/bin/bash
# Run this script on your EC2 instance to set up and run the bot

echo "============================================"
echo "  Setting up Kishore's File Fetch Bot"
echo "============================================"

# Update system
sudo apt update -y && sudo apt upgrade -y

# Install Python 3.11 (more stable than 3.14 for Pyrogram)
sudo apt install -y python3.11 python3.11-pip python3.11-venv git

# Create a virtual environment
cd /home/ubuntu/filebot
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install pyrogram tgcrypto python-dotenv

echo "✅ Dependencies installed"

# Create systemd service for 24/7 auto-restart
sudo tee /etc/systemd/system/filebot.service > /dev/null <<EOF
[Unit]
Description=Kishore File Fetch Telegram Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/filebot
ExecStart=/home/ubuntu/filebot/venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable filebot
sudo systemctl start filebot

echo "============================================"
echo "✅ Bot is running 24/7 as a systemd service!"
echo ""
echo "Useful commands:"
echo "  sudo systemctl status filebot   → Check status"
echo "  sudo systemctl restart filebot  → Restart bot"
echo "  sudo systemctl stop filebot     → Stop bot"
echo "  journalctl -u filebot -f        → View live logs"
echo "============================================"
