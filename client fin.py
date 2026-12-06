#!/usr/bin/env python3

import os
import time
import fcntl
import uuid
import json

PATH = "/media/sf_pingpong/pingpong.txt"
POLL = 0.5
TIMEOUT = 30

MY_ID = uuid.uuid4().hex[:6]
message = ""  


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


def write_if_empty(text):
    fd = os.open(PATH, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        lock(fd)
        if os.read(fd, 1024).strip() != b"":
            return False
        os.lseek(fd, 0, os.SEEK_SET)
        os.ftruncate(fd, 0)
        os.write(fd, text.encode())
        os.fsync(fd)
        return True
    finally:
        os.close(fd)


def get_answer():
    text = read_file()
    try:
        value = list(json.loads(text)[MY_ID].values())[0]
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        return ""
    if value == "":
        return ""  
    return text


def main():
    global message
    print(f"[client] мой id: {MY_ID}")
    word = input("[client] введите сообщение: ")
    state = "SEND"

    while True:
        if state == "SEND":
            message = json.dumps({MY_ID: {word: ""}})
            if write_if_empty(message):
                print(f"[client] отправлено {message}")
                start = time.time()
                state = "WAIT_PONG"
            else:
                time.sleep(POLL)

        elif state == "WAIT_PONG":
            answer = get_answer()
            if answer != "":
                write_file("")
                state = "DONE"
            elif time.time() - start > TIMEOUT:
                print("[client] таймаут: сервер не ответил")
                if read_file() == message:  
                    write_file("")  
                return
            else:
                time.sleep(POLL)

        elif state == "DONE":
            print(f"[client] ответ сервера: {answer}")
            word = input("[client] введите сообщение: ")
            state = "SEND"


try:
    main()
except KeyboardInterrupt:
    if message != "" and read_file() == message:  
        write_file("")  
    print("\n[client] остановлен")

