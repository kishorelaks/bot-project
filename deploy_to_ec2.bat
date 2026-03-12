@echo off
echo ============================================
echo   Uploading bot to EC2 instance
echo ============================================

SET EC2_IP=3.85.50.18
SET KEY_FILE=C:\Users\kisho\Downloads\GDRIVE\drive.pem
SET REMOTE_DIR=/home/ubuntu/filebot

echo Creating remote directory...
ssh -i %KEY_FILE% ubuntu@%EC2_IP% "mkdir -p %REMOTE_DIR%"

echo Uploading bot files...
scp -i %KEY_FILE% main.py ubuntu@%EC2_IP%:%REMOTE_DIR%/
scp -i %KEY_FILE% config.py ubuntu@%EC2_IP%:%REMOTE_DIR%/
scp -i %KEY_FILE% requirements.txt ubuntu@%EC2_IP%:%REMOTE_DIR%/
scp -i %KEY_FILE% .env ubuntu@%EC2_IP%:%REMOTE_DIR%/
scp -i %KEY_FILE% ec2_setup.sh ubuntu@%EC2_IP%:%REMOTE_DIR%/

echo Uploading session files (so you don't need to login again)...
if exist user_session.session (
    scp -i %KEY_FILE% user_session.session ubuntu@%EC2_IP%:%REMOTE_DIR%/
    echo User session uploaded!
) else (
    echo WARNING: user_session.session not found. Run create_session.py first!
)

if exist files.db (
    scp -i %KEY_FILE% files.db ubuntu@%EC2_IP%:%REMOTE_DIR%/
    echo File database uploaded!
)

echo.
echo ============================================
echo Running setup on EC2...
echo ============================================
ssh -i %KEY_FILE% ubuntu@%EC2_IP% "cd %REMOTE_DIR% && chmod +x ec2_setup.sh && bash ec2_setup.sh"

echo.
echo ============================================
echo ✅ Bot deployed and running 24/7 on EC2!
echo.
echo To check status:
echo ssh -i %KEY_FILE% ubuntu@%EC2_IP% "sudo systemctl status filebot"
echo.
echo To view live logs:
echo ssh -i %KEY_FILE% ubuntu@%EC2_IP% "journalctl -u filebot -f"
echo ============================================
pause
