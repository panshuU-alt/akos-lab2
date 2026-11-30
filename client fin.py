#!/usr/bin/env python3

import os
import time
import fcntl
import random

PATH = "/media/sf_pingpong/pingpong.txt"
POLL = 0.5
TIMEOUT = 30
COUNT = 3
MY_ID = str(random.randint(100000, 999999))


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
    state = "SEND"
    done = 0

    print(f"[client] мой id: {MY_ID}")

    while True:
        if state == "SEND":
            if read_file() == "":
                write_file(MY_ID + ";ping")
                print(f"[client] отправлен {MY_ID};ping")
                start = time.time()
                state = "WAIT_PONG"
            else:
                time.sleep(POLL)

        elif state == "WAIT_PONG":
            if read_file() == MY_ID + ";pong":
                write_file("")
                state = "DONE"
            elif time.time() - start > TIMEOUT:
                print("[client] таймаут: сервер не ответил")
                return
            else:
                time.sleep(POLL)

        elif state == "DONE":
            done = done + 1
            if COUNT == 0:
                print(f"[client] получен {MY_ID};pong, обмен {done} завершён")
            else:
                print(
                    f"[client] получен {MY_ID};pong, обмен {done} из {COUNT} завершён"
                )
            if COUNT == 0 or done < COUNT:
                time.sleep(1)
                state = "SEND"
            else:
                return


main()
