#!/bin/bash

# Katna安装脚本
echo "开始安装Katna依赖..."

# 安装系统依赖
apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1-mesa-dev \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 安装Python依赖
pip install psutil opencv-contrib-python numpy scipy scikit-learn scikit-image imageio-ffmpeg ffmpy

echo "Katna依赖安装完成！"
