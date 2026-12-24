class SPLError(Exception):
    def __init__(self, message, line=None, column=None, kind="SPL error"):
        self.message = message
        self.line = line
        self.column = column
        self.kind = kind
        super().__init__(str(self))
    def __str__(self):
        if self.line is not None and self.column is not None:
            return f"{self.kind} [line {self.line}, col {self.column}]: {self.message}"
        if self.line is not None:
            return f"{self.kind} [line {self.line}]: {self.message}"
        return f"{self.kind}: {self.message}"
class SPLSyntaxError(SPLError):
    def __init__(self, message, line=None, column=None):
        super().__init__(message, line=line, column=column, kind="Syntax error")
class SPLRuntimeError(SPLError):
    def __init__(self, message, line=None, column=None):
        super().__init__(message, line=line, column=column, kind="Runtime error")
class SPLNameError(SPLRuntimeError):
    def __init__(self, message, line=None, column=None):
        super().__init__(message, line=line, column=column)
        self.kind = "Name error"
class SPLTypeError(SPLRuntimeError):
    def __init__(self, message, line=None, column=None):
        super().__init__(message, line=line, column=column)
        self.kind = "Type error"
class SPLExit(Exception):
    def __init__(self, code=0):
        self.code = code
        super().__init__(f"SPL exit with code {code}")

EXIT_CODES = {
    0: {"ru": "Успешное завершение", "en": "Success", "zh": "成功完成", "id": "Selesai sukses", "ko": "성공", "mu": "Всё чётко, успех-то"},
    1: {"ru": "Общая ошибка", "en": "General error", "zh": "一般错误", "id": "Error umum", "ko": "일반 오류", "mu": "Общая ошибка, апокалипсис-то"},
    2: {"ru": "Ошибка ввода/файла", "en": "Input/file error", "zh": "输入/文件错误", "id": "Error input/file", "ko": "입력/파일 오류", "mu": "Файл не нашёлся, входъ-выходъ"},
    3: {"ru": "Ошибка компиляции (синтаксис)", "en": "Compilation (syntax) error", "zh": "编译（语法）错误", "id": "Error kompilasi (sintaks)", "ko": "컴파일(문법) 오류", "mu": "Синтаксис-хаос, компиляция не прошла"},
    4: {"ru": "Ошибка выполнения (runtime)", "en": "Runtime error", "zh": "运行时错误", "id": "Error runtime", "ko": "런타임 오류", "mu": "Ошибка при исполнении, бурмалда"},
    5: {"ru": "Ошибка имени", "en": "Name error", "zh": "名称错误", "id": "Error nama", "ko": "이름 오류", "mu": "Имя не найдено, Ч-то нету"},
    6: {"ru": "Ошибка типа", "en": "Type error", "zh": "类型错误", "id": "Error tipe", "ko": "타입 오류", "mu": "Тип не тот, реално косяк"},
    7: {"ru": "Ошибка библиотеки", "en": "Library error", "zh": "库错误", "id": "Error library", "ko": "라이브러리 오류", "mu": "Библиотека пропала, фог-зона"},
    8: {"ru": "Ошибка деления на ноль", "en": "Division by zero", "zh": "除以零", "id": "Pembagian dengan nol", "ko": "0으로 나누기", "mu": "На ноль делить - апокалипсис-то"},
    9: {"ru": "Превышен лимит цикла", "en": "Loop limit exceeded", "zh": "循环次数超限", "id": "Batas loop terlampaui", "ko": "반복 횟수 초과", "mu": "Цикл зациклился, бесконечность"},
    10: {"ru": "Неизвестный код завершения", "en": "Unknown exit code", "zh": "未知退出代码", "id": "Kode keluar tidak dikenal", "ko": "알 수 없는 종료 코드", "mu": "Код не знаю, нуу-у"},
}

def get_exit_code_info(code, lang="ru"):
    if code in EXIT_CODES:
        return EXIT_CODES[code].get(lang, EXIT_CODES[code]["ru"])
    return EXIT_CODES[10].get(lang, EXIT_CODES[10]["ru"])
