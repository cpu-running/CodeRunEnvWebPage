#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动本地服务器.py —— 带 COOP/COEP 响应头的本地静态服务器

用法：
    python 启动本地服务器.py [端口] [页面文件或目录]

示例：
    python 启动本地服务器.py                              # 8000 端口，当前目录
    python 启动本地服务器.py 8080                          # 指定端口
    python 启动本地服务器.py 8080 Python在线运行环境.html   # 指定端口 + 指定页面
    python 启动本地服务器.py 8000 /path/to/dir             # 指定端口 + 指定目录

为什么需要它：
    交互式 input()/scanf() 与「停止」按钮依赖 SharedArrayBuffer，
    浏览器要求页面处于 cross-origin isolated 状态才开放它。
    本服务器会为所有响应附加：
        Cross-Origin-Opener-Policy: same-origin
        Cross-Origin-Embedder-Policy: credentialless
"""

import sys

# 防止有人在网页版 Python（Pyodide）里运行本脚本
if sys.platform == "emscripten":
    print("⚠ 本脚本需要在电脑的系统 Python 里运行，不能在网页版 Python 环境中运行。")
    print("  浏览器没有监听端口的能力。请下载本文件后用系统 Python 执行。")
    sys.exit(1)

import functools
import http.server
import os
import socketserver
import threading
import webbrowser


class CoopCoepHandler(http.server.SimpleHTTPRequestHandler):
    """SimpleHTTPRequestHandler + cross-origin isolation 响应头"""

    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "credentialless")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("  %s - %s\n" % (self.address_string(), fmt % args))


class ReuseTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    port = 8000
    args = sys.argv[1:]
    if args:
        try:
            port = int(args[0])
            args = args[1:]
        except ValueError:
            pass  # 第一个参数不是端口号，按路径处理

    directory = os.getcwd()
    page = None
    if args:
        target = args[0]
        if os.path.isdir(target):
            directory = os.path.abspath(target)
        elif os.path.isfile(target):
            directory = os.path.abspath(os.path.dirname(target) or ".")
            page = os.path.basename(target)
        else:
            print("⚠ 找不到：%s（将按当前目录启动）" % target)

    handler = functools.partial(CoopCoepHandler, directory=directory)
    try:
        server = ReuseTCPServer(("", port), handler)
    except OSError as e:
        print("✗ 端口 %d 启动失败：%s" % (port, e))
        print("  换个端口试试：python 启动本地服务器.py 8080")
        sys.exit(1)

    url = "http://localhost:%d/%s" % (port, page or "")
    print("=" * 58)
    print("  本地服务器已启动（已附带 SharedArrayBuffer 所需响应头）")
    print("  目录：%s" % directory)
    print("  地址：%s" % url)
    print("  按 Ctrl+C 停止")
    print("=" * 58)

    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
