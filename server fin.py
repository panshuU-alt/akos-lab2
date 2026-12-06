#!/usr/bin/env python3

import json
import os
import re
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


def parse(content):
    try:
        data = json.loads(content)
    except ValueError:
        return None
    if not isinstance(data, dict) or len(data) != 1:
        return None

    key = list(data)[0]
    message = data[key]

    if not re.fullmatch(r"[0-9a-f]{6}", key):  # id: ровно 6 hex-символов
        return None

    if not isinstance(message, dict) or len(message) != 1:
        return None

    word = list(message)[0]
    return key, word, message[word]


def find_id(content):
    match = re.match(r'\s*\{\s*"([0-9a-f]{6})"', content)
    if match:
        return match.group(1)
    return None


def is_reply(value):
    return isinstance(value, str) and (value == "pong" or value.startswith("error"))


def main():
    state = "WAIT"

    print("[server] жду сообщение")

    while True:
        if state == "WAIT":
            content = read_file()
            message = parse(content)
            if content == "":
                time.sleep(POLL)
            elif message is not None and is_reply(message[2]):
                time.sleep(POLL) 
            else:
                state = "CHECK"

        elif state == "CHECK":
            if message is None or message[2] != "": 
                state = "ERROR"
            else:
                state = "REPLY"

        elif state == "ERROR":
            print(f"[server] ошибка: неверный формат {content!r}")
            client_id = find_id(content)
            if client_id is None:
                print("[server] адресата определить нельзя, очищаю файл")
                write_file("")
            else:
                print(f"[server] отправляю ошибку клиенту {client_id}")
                write_file(json.dumps({client_id: {"error": "error: неверный формат сообщения"}}, ensure_ascii=False))
            state = "WAIT"

        elif state == "REPLY":
            client_id, word, _ = message
            if word == "ping":
                answer = "pong"
            else:
                answer = "error"
            print(f"[server] от {client_id}: {word} -> {answer}")
            write_file(json.dumps({client_id: {word: answer}}))
            state = "WAIT"


try:
    main()
except KeyboardInterrupt:
    print("\n[server] остановлен")

