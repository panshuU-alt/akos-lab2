#!/usr/bin/env python3

import json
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

    
def parse(content):
    try:
        data = json.loads(content)
    except ValueError:
        return None
    if not isinstance(data, dict) or len(data) != 1:
        return None
        
    # разбирает {"id": {"слово": значение}}   
    key = list(data)[0]
    message = data[key]
    
    # вот тут я хз надо вообще проверять что тут 6 символов или пох
    if len(key) != 6:
        return None
        
    if not isinstance(message, dict) or len(message) != 1:
        return None
        
    word = list(message)[0]
    
    # возвращает (id, слово, значение) или None, если формат неверный
    return key, word, message[word]


def main():
    state = "WAIT"
    message = None

    print("[server] жду сообщение")

    while True:
        if state == "WAIT":
            content = read_file()
            message = parse(content)
            if content == "":
                time.sleep(POLL)
            elif message is not None and message[2] in ("pong", "error"):
                time.sleep(POLL)  # это уже ответ сервера, ход клиента
            else:
                state = "CHECK"

        elif state == "CHECK":
            if message is None:
                state = "ERROR"
            else:
                state = "REPLY"

        elif state == "ERROR":
            print(f"[server] ошибка: неверный формат {content!r}, очищаю")
            write_file("")
            state = "WAIT"

        elif state == "REPLY":
            client_id, word, value = message
            if word == "ping":
                answer = "pong"
            else:
                answer = "error"
            print(f"[server] от {client_id}: {word} -> {answer}")
            write_file(json.dumps({client_id: {word: answer}}))
            state = "WAIT"



main()
