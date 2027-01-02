"""Temporary: keep every processor busy."""
import multiprocessing, os
def spin():
    while True: pass
if __name__ == "__main__":
    for _ in range(os.cpu_count() * 2):
        multiprocessing.Process(target=spin).start()
