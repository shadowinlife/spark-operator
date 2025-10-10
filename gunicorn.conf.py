# gunicorn.conf.py
bind = "127.0.0.1:2333"  # Gunicorn 监听的地址和端口
workers = 2               # 工作进程数
worker_class = "sync"     # 工作进程类型
worker_connections = 100 # 每个进程的最大连接数
timeout = 30
keepalive = 2
max_requests = 100
max_requests_jitter = 100
preload_app = True
daemon = False
# 进程名称（便于 ps 查看）
proc_name = "myflaskapp"
