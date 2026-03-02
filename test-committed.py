def hello():
    print("hello world")

def add(a, b):
    return a + b

class Calculator:
    def __init__(self):
        self.history = []

    def compute(self, x, y):
        result = x + y
        self.history.append(result)
        return result
