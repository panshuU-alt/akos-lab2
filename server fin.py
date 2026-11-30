#!/usr/bin/env python3

import os
import time
import fcntl

PATH = "/media/sf_pingpong/pingpong.txt"
POLL = 0.5


def lock(fd):
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
    except OSError:
        pass


def read_file():
    fd = os.open(PATH, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        lock(fd)
        data = os.read(fd, 1024)
    finally:
        os.close(fd)
    return data.decode(errors="replace").strip()


def write_file(text):
    fd = os.open(PATH, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        lock(fd)
        os.ftruncate(fd, 0)
        os.write(fd, text.encode())
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    state = "WAIT"

    print("[server] жду ping")

    while True:
        if state == "WAIT":
            content = read_file()
            if content == "" or content.endswith(";pong"):
                time.sleep(POLL)
            else:
                state = "CHECK"

        elif state == "CHECK":
            client_id = content.removesuffix(";ping")
            if content.endswith(";ping") and client_id.isdigit():
                state = "REPLY"
            else:
                state = "ERROR"

        elif state == "ERROR":
            print(f"[server] ошибка: в файле {content!r}, очищаю")
            write_file("")
            state = "WAIT"

        elif state == "REPLY":
            print(f"[server] получен ping от {client_id}, отвечаю pong")
            write_file(client_id + ";pong")
            state = "WAIT"


main()
