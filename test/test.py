import time

def demo():
    yield 1
    time.sleep(1)
    yield 2
    time.sleep(1)
    yield 3

def demo2():
    yield 4
    time.sleep(1)
    yield 5
    time.sleep(1)
    yield 6

g = demo()
g2 = demo2()
print(next(g)) # 1
print(next(g2)) # 4
print(next(g)) # 2
print(next(g2)) # 5
print(next(g)) # 3
print(next(g2)) # 6