#!/usr/bin/env python3 

import os
import time
import fcntl
import uuid
import json

PATH = "/media/sf_pingpong/pingpong.txt"
POLL = 0.5 # каждые 0.5 сек лезем в файл и смотрим
TIMEOUT = 30 # если прошло больше чем 30 сек, устали ждать, сервак не отвечает

MY_ID = uuid.uuid4().hex[:6] 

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


def get_answer(word):
    # значение по нашему id и слову, пусто, пока сервер не ответил
    try:
        return json.loads(read_file())[str(MY_ID)][word]
    except (ValueError, KeyError, TypeError):
        return ""


def main():

    print(f"[client] мой id: {MY_ID}")
    word = input("[client] введите сообщение: ")
    state = "SEND"

    while True:
        if state == "SEND":
            if read_file() == "":
                message = json.dumps({MY_ID: {word: ""}})
                write_file(message)
                print(f"[client] отправлено {message}")
                start = time.time() # фиксируем время отправки пинга
                state = "WAIT_PONG"
            else:
                time.sleep(POLL)

        elif state == "WAIT_PONG":
            answer = get_answer(word)
            if answer != "":
                write_file("")
                state = "DONE"
            elif time.time() - start > TIMEOUT:
                print("[client] таймаут: сервер не ответил")
                return
            else:
                time.sleep(POLL)


            
        elif state == "DONE":
            # красивый JSON, заново собираем словарь, чтобы print выглядел как {"54d73c": {"ping": "pong"}}
            print(f"[client] ответ сервера: {json.dumps({MY_ID: {word: answer}})}")
            word = input("[client] введите сообщение: ")
            state = "SEND"



main()
