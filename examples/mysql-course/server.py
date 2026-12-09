#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻量级答案保存服务
运行: python server.py
然后在浏览器打开 http://127.0.0.1:5500
答案自动保存到 answers-saved/ 目录
"""
import os
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

# 创建答案保存目录
ANSWERS_DIR = Path(__file__).parent / "answers-saved"
ANSWERS_DIR.mkdir(exist_ok=True)


class CourseHandler(SimpleHTTPRequestHandler):
    """自定义 HTTP 处理器"""
    
    def end_headers(self):
        """添加 CORS 头"""
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()
    
    def do_OPTIONS(self):
        """处理 CORS preflight"""
        self.send_response(200)
        self.end_headers()
    
    def do_POST(self):
        """处理答案保存请求"""
        if self.path == "/save":
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_length).decode("utf-8")
                data = json.loads(body)
                
                # 生成文件名：lesson-01-m1-routing.json
                lesson_id = data.get("lesson", "unknown")
                filename = f"{lesson_id}.json"
                filepath = ANSWERS_DIR / filename
                
                # 保存到文件
                with open(filepath, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                # 返回成功响应
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                response = {"ok": True, "file": filename}
                self.wfile.write(json.dumps(response).encode("utf-8"))
                
                print(f"✓ 保存答案: {filename}")
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                response = {"ok": False, "error": str(e)}
                self.wfile.write(json.dumps(response).encode("utf-8"))
                print(f"✗ 保存失败: {e}")
        else:
            super().do_POST()
    
    def log_message(self, format, *args):
        """简化日志"""
        pass  # 不输出每个请求日志


def run_server():
    """启动服务器"""
    import sys
    PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5500
    # 0.0.0.0 = 监听所有网卡（含 Tailscale 虚拟网卡），
    # iPad 装 Tailscale 后通过 PC 的 Tailscale IP 访问
    SERVER_ADDR = ("0.0.0.0", PORT)
    
    server = HTTPServer(SERVER_ADDR, CourseHandler)
    
    # 显示本机所有 IP，方便找到 Tailscale IP
    import socket
    print(f"🚀 课程服务已启动")
    print(f"📖 本机: http://127.0.0.1:{PORT}")
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            print(f"📖 可访问: http://{ip}:{PORT}")
    except Exception:
        pass
    print(f"💾 答案保存到: {ANSWERS_DIR.absolute()}")
    print(f"⏹️  按 Ctrl+C 停止服务\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n⏹️  服务已停止")
        server.server_close()


if __name__ == "__main__":
    run_server()
