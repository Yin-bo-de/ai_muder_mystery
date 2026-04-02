#!/bin/bash

# 启动后端服务脚本

# 输出彩色文本的函数
print_green() {
    echo -e "\033[32m$1\033[0m"
}

print_yellow() {
    echo -e "\033[33m$1\033[0m"
}

print_red() {
    echo -e "\033[31m$1\033[0m"
}

print_green "=== 启动后端服务 ==="

# 检查是否存在虚拟环境
if [ ! -d "venv" ]; then
    print_yellow "虚拟环境不存在，正在创建..."
    python3 -m venv venv
    print_green "虚拟环境创建成功"
fi

# 激活虚拟环境
print_yellow "激活虚拟环境..."
source venv/bin/activate

# 设置PYTHONPATH
print_yellow "设置PYTHONPATH..."
export PYTHONPATH=/Users/yinbo/AI_Project/AI_jubensha

# 检查并kill占用8000端口的进程
print_yellow "检查8000端口占用情况..."
PORT=8000
PID=$(lsof -t -i:$PORT 2>/dev/null)

if [ ! -z "$PID" ]; then
    print_red "发现占用8000端口的进程，PID: $PID，正在终止..."
    kill -9 $PID 2>/dev/null
    if [ $? -eq 0 ]; then
        print_green "进程已成功终止"
    else
        print_red "终止进程失败，可能需要sudo权限"
    fi
else
    print_green "8000端口未被占用"
fi

# 进入backend目录
print_yellow "进入backend目录..."
cd backend

# 启动服务
print_green "启动后端服务..."
uvicorn main:app --reload --host 0.0.0.0 --port 8000
