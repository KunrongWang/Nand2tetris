import os, sys, re

KEYWORDS = {'class','constructor','function','method','field','static','var','int','char','boolean','void','true','false','null','this','let','do','if','else','while','return'}
SYMBOLS = {'{','}','(',')','[',']','.',',',';','+','-','*','/','&','|','<','>','=','~'}

class Tokenizer:

    def __init__(self, input_file):
        self.input_file = input_file
        self.tokens = []
        self.current_token = 0
        self.KEYWORDS = KEYWORDS
        self.SYMBOLS = SYMBOLS

    def removeComments(self, content):
        content = re.sub(r"/\*.*?\*/", "", content, flags=re.DOTALL)
        content = re.sub(r"//[^\n]*", "", content)
        return content
    
    def hasMoreTokens(self):
        return self.current_token < len(self.tokens)
    
    def advance(self):
        if self.hasMoreTokens():
            self.current_token += 1
    
    def tokenType(self):
        token = self.tokens[self.current_token]
        if token in self.KEYWORDS:
            return "KEYWORD"
        elif re.match(r'^[a-zA-Z_]\w*$', token):
            return "IDENTIFIER"
        elif re.match(r'^\d+$', token):
            return "INT_CONST"
        elif re.match(r'^".*"$', token):
            return "STRING_CONST"
        else:
            return "SYMBOL"
    
    def keyword(self):
        if self.tokenType() == "KEYWORD":
            return self.tokens[self.current_token]
    
    def symbol(self):
        if self.tokenType() == "SYMBOL":
            return self.tokens[self.current_token]
    
    def identifier(self):
        if self.tokenType() == "IDENTIFIER":
            return self.tokens[self.current_token]
    
    def intVal(self):
        if self.tokenType() == "INT_CONST":
            return int(self.tokens[self.current_token])
        
    def stringVal(self):
        if self.tokenType() == "STRING_CONST":
            return self.tokens[self.current_token][1:-1]
    
    def tokenize(self):
        with open(self.input_file, 'r') as file:
            content = file.read()
            content = self.removeComments(content)
            token_re = re.compile(r'"[^"\n]*"|\d+|[a-zA-Z_]\w*|[^\s]')
            self.tokens = [t for t in token_re.findall(content) if t != '"']
        self.current_token = 0


class SymbolTable:

    def __init__(self):
        self.class_scope = {}
        self.subroutine_scope = {}
        self.static_index = 0
        self.field_index = 0
        self.arg_index = 0
        self.var_index = 0

    def startSubroutine(self):
        self.subroutine_scope = {}
        self.arg_index = 0
        self.var_index = 0

    def define(self, name, type_, kind):
        if kind == "static":
            self.class_scope[name] = (type_, kind, self.static_index)
            self.static_index += 1
        elif kind == "field":
            self.class_scope[name] = (type_, kind, self.field_index)
            self.field_index += 1
        elif kind == "arg":
            self.subroutine_scope[name] = (type_, kind, self.arg_index)
            self.arg_index += 1
        elif kind == "var":
            self.subroutine_scope[name] = (type_, kind, self.var_index)
            self.var_index += 1

    def varCount(self, kind):
        if kind == "static":
            return self.static_index
        elif kind == "field":
            return self.field_index
        elif kind == "arg":
            return self.arg_index
        elif kind == "var":
            return self.var_index
        return 0

    def kindOf(self, name):
        if name in self.subroutine_scope:
            return self.subroutine_scope[name][1]
        if name in self.class_scope:
            return self.class_scope[name][1]
        return None

    def typeOf(self, name):
        if name in self.subroutine_scope:
            return self.subroutine_scope[name][0]
        if name in self.class_scope:
            return self.class_scope[name][0]
        return None

    def indexOf(self, name):
        if name in self.subroutine_scope:
            return self.subroutine_scope[name][2]
        if name in self.class_scope:
            return self.class_scope[name][2]
        return -1


class VMWriter:

    def __init__(self, output_file):
        self.output = open(output_file, 'w')

    def writePush(self, segment, index):
        self.output.write(f"push {segment} {index}\n")

    def writePop(self, segment, index):
        self.output.write(f"pop {segment} {index}\n")

    def writeArithmetic(self, command):
        self.output.write(f"{command}\n")

    def writeLabel(self, label):
        self.output.write(f"label {label}\n")

    def writeGoto(self, label):
        self.output.write(f"goto {label}\n")

    def writeIf(self, label):
        self.output.write(f"if-goto {label}\n")

    def writeCall(self, name, nArgs):
        self.output.write(f"call {name} {nArgs}\n")

    def writeFunction(self, name, nLocals):
        self.output.write(f"function {name} {nLocals}\n")

    def writeReturn(self):
        self.output.write("return\n")

    def close(self):
        self.output.close()


class CompilationEngine:

    def __init__(self, tokenizer, output_file):
        self.tokenizer = tokenizer
        self.vm = VMWriter(output_file)
        self.sym_table = SymbolTable()
        self.class_name = ""
        self.subroutine_name = ""
        self.label_counter = 0

    def compileClass(self):
        self.tokenizer.advance()
        self.class_name = self.tokenizer.identifier()
        self.tokenizer.advance()
        self.tokenizer.advance()

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() in {"static", "field"}:
            self.compileClassVarDec()

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() in {"constructor", "function", "method"}:
            self.compileSubroutine()

        self.vm.close()

    def compileClassVarDec(self):
        kind = self.tokenizer.keyword()
        self.tokenizer.advance()
        type_ = self._currentTokenStr()
        self.tokenizer.advance()
        name = self.tokenizer.identifier()
        self.tokenizer.advance()
        self.sym_table.define(name, type_, kind)

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ',':
            self.tokenizer.advance()
            name = self.tokenizer.identifier()
            self.tokenizer.advance()
            self.sym_table.define(name, type_, kind)

        self.tokenizer.advance()

    def compileSubroutine(self):
        sub_kind = self.tokenizer.keyword()
        self.tokenizer.advance()
        return_type = self._currentTokenStr()
        self.tokenizer.advance()
        self.subroutine_name = self.tokenizer.identifier()
        self.tokenizer.advance()

        self.sym_table.startSubroutine()

        if sub_kind == "method":
            self.sym_table.define("this", self.class_name, "arg")

        self.tokenizer.advance()
        self.compileParameterList()
        self.tokenizer.advance()

        self.compileSubroutineBody(sub_kind)

    def compileParameterList(self):
        if self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ')':
            return

        type_ = self._currentTokenStr()
        self.tokenizer.advance()
        name = self.tokenizer.identifier()
        self.tokenizer.advance()
        self.sym_table.define(name, type_, "arg")

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ',':
            self.tokenizer.advance()
            type_ = self._currentTokenStr()
            self.tokenizer.advance()
            name = self.tokenizer.identifier()
            self.tokenizer.advance()
            self.sym_table.define(name, type_, "arg")

    def compileSubroutineBody(self, sub_kind):
        self.tokenizer.advance()

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() == "var":
            self.compileVarDec()

        full_name = f"{self.class_name}.{self.subroutine_name}"
        n_locals = self.sym_table.varCount("var")
        self.vm.writeFunction(full_name, n_locals)

        if sub_kind == "constructor":
            n_fields = self.sym_table.varCount("field")
            self.vm.writePush("constant", n_fields)
            self.vm.writeCall("Memory.alloc", 1)
            self.vm.writePop("pointer", 0)
        elif sub_kind == "method":
            self.vm.writePush("argument", 0)
            self.vm.writePop("pointer", 0)

        self.compileStatements()

        self.tokenizer.advance()

    def compileVarDec(self):
        self.tokenizer.advance()
        type_ = self._currentTokenStr()
        self.tokenizer.advance()
        name = self.tokenizer.identifier()
        self.tokenizer.advance()
        self.sym_table.define(name, type_, "var")

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ',':
            self.tokenizer.advance()
            name = self.tokenizer.identifier()
            self.tokenizer.advance()
            self.sym_table.define(name, type_, "var")

        self.tokenizer.advance()

    def compileStatements(self):
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() in {"let", "if", "while", "do", "return"}:
            kw = self.tokenizer.keyword()
            if kw == "let":
                self.compileLet()
            elif kw == "if":
                self.compileIf()
            elif kw == "while":
                self.compileWhile()
            elif kw == "do":
                self.compileDo()
            elif kw == "return":
                self.compileReturn()

    def compileLet(self):
        self.tokenizer.advance()
        var_name = self.tokenizer.identifier()
        self.tokenizer.advance()

        is_array = False
        if self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == '[':
            is_array = True
            self.tokenizer.advance()
            self.compileExpression()
            self.tokenizer.advance()
            self._pushVar(var_name)
            self.vm.writeArithmetic("add")

        self.tokenizer.advance()
        self.compileExpression()

        if is_array:
            self.vm.writePop("temp", 0)
            self.vm.writePop("pointer", 1)
            self.vm.writePush("temp", 0)
            self.vm.writePop("that", 0)
        else:
            self._popVar(var_name)

        self.tokenizer.advance()

    def compileIf(self):
        label1 = self._newLabel()
        label2 = self._newLabel()

        self.tokenizer.advance()
        self.tokenizer.advance()
        self.compileExpression()
        self.tokenizer.advance()
        self.tokenizer.advance()

        self.vm.writeArithmetic("not")
        self.vm.writeIf(label1)
        self.compileStatements()
        self.vm.writeGoto(label2)
        self.vm.writeLabel(label1)
        self.tokenizer.advance()

        if self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() == "else":
            self.tokenizer.advance()
            self.tokenizer.advance()
            self.compileStatements()
            self.tokenizer.advance()

        self.vm.writeLabel(label2)

    def compileWhile(self):
        label1 = self._newLabel()
        label2 = self._newLabel()

        self.vm.writeLabel(label1)
        self.tokenizer.advance()
        self.tokenizer.advance()
        self.compileExpression()
        self.tokenizer.advance()
        self.tokenizer.advance()

        self.vm.writeArithmetic("not")
        self.vm.writeIf(label2)
        self.compileStatements()
        self.vm.writeGoto(label1)
        self.vm.writeLabel(label2)
        self.tokenizer.advance()

    def compileDo(self):
        self.tokenizer.advance()
        self.compileSubroutineCall()
        self.vm.writePop("temp", 0)
        self.tokenizer.advance()

    def compileReturn(self):
        self.tokenizer.advance()

        if self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ';':
            self.vm.writePush("constant", 0)
        else:
            self.compileExpression()

        self.vm.writeReturn()
        self.tokenizer.advance()

    def compileExpression(self):
        self.compileTerm()

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() in {'+', '-', '*', '/', '&', '|', '<', '>', '='}:
            op = self.tokenizer.symbol()
            self.tokenizer.advance()
            self.compileTerm()
            self._writeOp(op)

    def compileTerm(self):
        token_type = self.tokenizer.tokenType()

        if token_type == "INT_CONST":
            self.vm.writePush("constant", self.tokenizer.intVal())
            self.tokenizer.advance()
        elif token_type == "STRING_CONST":
            s = self.tokenizer.stringVal()
            self.vm.writePush("constant", len(s))
            self.vm.writeCall("String.new", 1)
            for c in s:
                self.vm.writePush("constant", ord(c))
                self.vm.writeCall("String.appendChar", 2)
            self.tokenizer.advance()
        elif token_type == "KEYWORD" and self.tokenizer.keyword() in {"true", "false", "null", "this"}:
            kw = self.tokenizer.keyword()
            if kw == "true":
                self.vm.writePush("constant", 0)
                self.vm.writeArithmetic("not")
            elif kw in {"false", "null"}:
                self.vm.writePush("constant", 0)
            elif kw == "this":
                self.vm.writePush("pointer", 0)
            self.tokenizer.advance()
        elif token_type == "IDENTIFIER":
            next_token = self._peekNext()

            if next_token == '[':
                name = self.tokenizer.identifier()
                self.tokenizer.advance()
                self.tokenizer.advance()
                self.compileExpression()
                self.tokenizer.advance()
                self._pushVar(name)
                self.vm.writeArithmetic("add")
                self.vm.writePop("pointer", 1)
                self.vm.writePush("that", 0)
            elif next_token in {'(', '.'}:
                self.compileSubroutineCall()
            else:
                name = self.tokenizer.identifier()
                self.tokenizer.advance()
                self._pushVar(name)
        elif token_type == "SYMBOL" and self.tokenizer.symbol() == '(':
            self.tokenizer.advance()
            self.compileExpression()
            self.tokenizer.advance()
        elif token_type == "SYMBOL" and self.tokenizer.symbol() in {'-', '~'}:
            op = self.tokenizer.symbol()
            self.tokenizer.advance()
            self.compileTerm()
            if op == '-':
                self.vm.writeArithmetic("neg")
            else:
                self.vm.writeArithmetic("not")

    def compileSubroutineCall(self):
        first_name = self.tokenizer.identifier()
        self.tokenizer.advance()

        if self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == '.':
            self.tokenizer.advance()
            sub_name = self.tokenizer.identifier()
            self.tokenizer.advance()

            obj_type = self.sym_table.typeOf(first_name)
            if obj_type is not None:
                self._pushVar(first_name)
                full_name = f"{obj_type}.{sub_name}"
                n_args = self._compileExpressionList() + 1
            else:
                full_name = f"{first_name}.{sub_name}"
                n_args = self._compileExpressionList()
        else:
            full_name = f"{self.class_name}.{first_name}"
            self.vm.writePush("pointer", 0)
            n_args = self._compileExpressionList() + 1

        self.vm.writeCall(full_name, n_args)

    def _compileExpressionList(self):
        self.tokenizer.advance()
        count = 0

        if self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ')':
            self.tokenizer.advance()
            return count

        self.compileExpression()
        count += 1

        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ',':
            self.tokenizer.advance()
            self.compileExpression()
            count += 1

        self.tokenizer.advance()
        return count

    def _currentTokenStr(self):
        t = self.tokenizer.tokenType()
        if t == "KEYWORD":
            return self.tokenizer.keyword()
        elif t == "IDENTIFIER":
            return self.tokenizer.identifier()
        elif t == "SYMBOL":
            return self.tokenizer.symbol()
        elif t == "INT_CONST":
            return str(self.tokenizer.intVal())
        elif t == "STRING_CONST":
            return self.tokenizer.stringVal()
        return ""

    def _peekNext(self):
        idx = self.tokenizer.current_token + 1
        if idx < len(self.tokenizer.tokens):
            return self.tokenizer.tokens[idx]
        return None

    def _newLabel(self):
        label = f"L{self.label_counter}"
        self.label_counter += 1
        return label

    def _pushVar(self, name):
        kind = self.sym_table.kindOf(name)
        index = self.sym_table.indexOf(name)
        seg = self._kindToSegment(kind)
        self.vm.writePush(seg, index)

    def _popVar(self, name):
        kind = self.sym_table.kindOf(name)
        index = self.sym_table.indexOf(name)
        seg = self._kindToSegment(kind)
        self.vm.writePop(seg, index)

    def _kindToSegment(self, kind):
        if kind == "static":
            return "static"
        elif kind == "field":
            return "this"
        elif kind == "arg":
            return "argument"
        elif kind == "var":
            return "local"
        return None

    def _writeOp(self, op):
        if op == '+':
            self.vm.writeArithmetic("add")
        elif op == '-':
            self.vm.writeArithmetic("sub")
        elif op == '*':
            self.vm.writeCall("Math.multiply", 2)
        elif op == '/':
            self.vm.writeCall("Math.divide", 2)
        elif op == '&':
            self.vm.writeArithmetic("and")
        elif op == '|':
            self.vm.writeArithmetic("or")
        elif op == '<':
            self.vm.writeArithmetic("lt")
        elif op == '>':
            self.vm.writeArithmetic("gt")
        elif op == '=':
            self.vm.writeArithmetic("eq")


class Main:
    
    def __init__(self, input_path):
        self.input_path = input_path

    def analyze(self):
        if os.path.isdir(self.input_path):
            for filename in os.listdir(self.input_path):
                if filename.endswith('.jack'):
                    self.process_file(os.path.join(self.input_path, filename))
        elif self.input_path.endswith('.jack'):
            self.process_file(self.input_path)
        else:
            print("Invalid input. Please provide a .jack file or a directory containing .jack files.")

    def process_file(self, file_path):
        output_file = file_path.replace('.jack', '.vm')
        
        tokenizer = Tokenizer(file_path)
        tokenizer.tokenize()
        
        engine = CompilationEngine(tokenizer, output_file)
        engine.compileClass()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python JackCompiler.py <input_file_or_directory>")
        sys.exit(1)

    input_path = sys.argv[1]
    analyzer = Main(input_path)
    analyzer.analyze()
