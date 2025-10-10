#!/bin/bash
# restart.sh

echo "Stopping Gunicorn..."

# 查找并杀死 master 进程
PID=$(ps aux | grep 'gunicorn' | grep -v grep | awk '{print $2}')
if [ -n "$PID" ]; then
    kill $PID
    echo "Gunicorn (PID: $PID) stopped."
else
    echo "No Gunicorn master process found."
fi

# 等待完全停止
sleep 2

echo "Starting Gunicorn..."
nohup gunicorn -c gunicorn.conf.py app:app 2>&1 > /dev/null &

echo "Gunicorn restarted!"
