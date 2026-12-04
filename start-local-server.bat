@echo off
cd /d "%~dp0"
echo 本地阅读地址: http://127.0.0.1:8888/
echo 笑傲股市: http://127.0.0.1:8888/books/how-to-make-money-in-stocks/
echo 按 Ctrl+C 停止服务
py -3 -m http.server 8888
