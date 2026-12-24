from .errors import SPLNameError
class Environment:
    def __init__(self, parent=None):
        self.parent = parent
        self.values = {}
    def define(self, name, value):
        self.values[name] = value
    def get(self, name, line=None, column=None):
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name, line=line, column=column)
        raise SPLNameError(f"Unknown variable '{name}'", line=line, column=column)
    def set(self, name, value, line=None, column=None):
        self.values[name] = value
        return value
