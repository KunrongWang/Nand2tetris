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

class CompilationEngine:

    def __init__(self, tokenizer, output_file):
        self.tokenizer = tokenizer
        self.output_file = output_file
        self.indent_level = 0
        self.f = open(output_file, 'w')

    def writeLine(self, line):
        self.f.write("  " * self.indent_level + line + "\n")
    
    def close(self):
        self.f.close()

    def writeToken(self):
        token_type = self.tokenizer.tokenType()
        token = self.tokenizer.tokens[self.tokenizer.current_token]
        escaped = self.escape(token)
        if token_type == "KEYWORD":
            self.writeLine(f"<keyword> {token} </keyword>")
        elif token_type == "SYMBOL":
            self.writeLine(f"<symbol> {escaped} </symbol>")
        elif token_type == "IDENTIFIER":
            self.writeLine(f"<identifier> {token} </identifier>")
        elif token_type == "INT_CONST":
            self.writeLine(f"<integerConstant> {token} </integerConstant>")
        elif token_type == "STRING_CONST":
            self.writeLine(f"<stringConstant> {token[1:-1]} </stringConstant>")

    def escape(self, token):
        if token == '&':
            return '&amp;'
        elif token == '<':
            return '&lt;'
        elif token == '>':
            return '&gt;'
        return token

    def compileClass(self):
        self.writeLine("<class>")
        self.indent_level += 1
        self.writeToken()  # 'class'
        self.tokenizer.advance()
        self.writeToken()  # className
        self.tokenizer.advance()
        self.writeToken()  # '{'
        self.tokenizer.advance()
        
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() in {"static", "field"}:
            self.compileClassVarDec()
        
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() in {"constructor", "function", "method"}:
            self.compileSubroutine()
        
        self.writeToken()  # '}'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</class>")
        self.close()
    
    def compileClassVarDec(self):
        self.writeLine("<classVarDec>")
        self.indent_level += 1
        self.writeToken()  # 'static' or 'field'
        self.tokenizer.advance()
        self.writeToken()  # type
        self.tokenizer.advance()
        self.writeToken()  # varName
        self.tokenizer.advance()
        
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() == ',':
            self.writeToken()  # ','
            self.tokenizer.advance()
            self.writeToken()  # varName
            self.tokenizer.advance()
        
        self.writeToken()  # ';'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</classVarDec>")

    def compileSubroutine(self):
        self.writeLine("<subroutineDec>")
        self.indent_level += 1
        self.writeToken()  # 'constructor' | 'function' | 'method'
        self.tokenizer.advance()
        self.writeToken()  # 'void' | type
        self.tokenizer.advance()
        self.writeToken()  # subroutineName
        self.tokenizer.advance()
        self.writeToken()  # '('
        self.tokenizer.advance()
        self.compileParameterList()
        self.writeToken()  # ')'
        self.tokenizer.advance()
        self.compileSubroutineBody()
        self.indent_level -= 1
        self.writeLine("</subroutineDec>")

    def compileParameterList(self):
        self.writeLine("<parameterList>")
        self.indent_level += 1
        if self.tokenizer.symbol() != ')':
            self.writeToken()  # type
            self.tokenizer.advance()
            self.writeToken()  # varName
            self.tokenizer.advance()
            while self.tokenizer.symbol() == ',':
                self.writeToken()  # ','
                self.tokenizer.advance()
                self.writeToken()  # type
                self.tokenizer.advance()
                self.writeToken()  # varName
                self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</parameterList>")

    def compileSubroutineBody(self):
        self.writeLine("<subroutineBody>")
        self.indent_level += 1
        self.writeToken()  # '{'
        self.tokenizer.advance()
        
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() == "var":
            self.compileVarDec()
        
        self.compileStatements()
        
        self.writeToken()  # '}'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</subroutineBody>")
    
    def compileVarDec(self):
        self.writeLine("<varDec>")
        self.indent_level += 1
        self.writeToken()  # 'var'
        self.tokenizer.advance()
        self.writeToken()  # type
        self.tokenizer.advance()
        self.writeToken()  # varName
        self.tokenizer.advance()
        
        while self.tokenizer.hasMoreTokens() and self.tokenizer.symbol() == ',':
            self.writeToken()  # ','
            self.tokenizer.advance()
            self.writeToken()  # varName
            self.tokenizer.advance()
        
        self.writeToken()  # ';'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</varDec>")

    def compileStatements(self):
        self.writeLine("<statements>")
        self.indent_level += 1
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "KEYWORD" and self.tokenizer.keyword() in {"let", "if", "while", "do", "return"}:
            if self.tokenizer.keyword() == "let":
                self.compileLet()
            elif self.tokenizer.keyword() == "if":
                self.compileIf()
            elif self.tokenizer.keyword() == "while":
                self.compileWhile()
            elif self.tokenizer.keyword() == "do":
                self.compileDo()
            elif self.tokenizer.keyword() == "return":
                self.compileReturn()
        self.indent_level -= 1
        self.writeLine("</statements>")

    def compileLet(self):
        self.writeLine("<letStatement>")
        self.indent_level += 1
        self.writeToken()  # 'let'
        self.tokenizer.advance()
        self.writeToken()  # varName
        self.tokenizer.advance()
        
        if self.tokenizer.symbol() == '[':
            self.writeToken()  # '['
            self.tokenizer.advance()
            self.compileExpression()
            self.writeToken()  # ']'
            self.tokenizer.advance()
        
        self.writeToken()  # '='
        self.tokenizer.advance()
        self.compileExpression()
        self.writeToken()  # ';'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</letStatement>")

    def compileIf(self):
        self.writeLine("<ifStatement>")
        self.indent_level += 1
        self.writeToken()  # 'if'
        self.tokenizer.advance()
        self.writeToken()  # '('
        self.tokenizer.advance()
        self.compileExpression()
        self.writeToken()  # ')'
        self.tokenizer.advance()
        self.writeToken()  # '{'
        self.tokenizer.advance()
        self.compileStatements()
        self.writeToken()  # '}'
        self.tokenizer.advance()
        
        if self.tokenizer.hasMoreTokens() and self.tokenizer.keyword() == "else":
            self.writeToken()  # 'else'
            self.tokenizer.advance()
            self.writeToken()  # '{'
            self.tokenizer.advance()
            self.compileStatements()
            self.writeToken()  # '}'
            self.tokenizer.advance()
        
        self.indent_level -= 1
        self.writeLine("</ifStatement>")

    def compileWhile(self):
        self.writeLine("<whileStatement>")
        self.indent_level += 1
        self.writeToken()  # 'while'
        self.tokenizer.advance()
        self.writeToken()  # '('
        self.tokenizer.advance()
        self.compileExpression()
        self.writeToken()  # ')'
        self.tokenizer.advance()
        self.writeToken()  # '{'
        self.tokenizer.advance()
        self.compileStatements()
        self.writeToken()  # '}'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</whileStatement>")
    
    def compileDo(self):
        self.writeLine("<doStatement>")
        self.indent_level += 1
        self.writeToken()  # 'do'
        self.tokenizer.advance()
        self.compileSubroutineCall()
        self.writeToken()  # ';'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</doStatement>")
    
    def compileReturn(self):
        self.writeLine("<returnStatement>")
        self.indent_level += 1
        self.writeToken()  # 'return'
        self.tokenizer.advance()
        
        if self.tokenizer.symbol() != ';':
            self.compileExpression()
        
        self.writeToken()  # ';'
        self.tokenizer.advance()
        self.indent_level -= 1
        self.writeLine("</returnStatement>")

    def compileExpression(self):
        self.writeLine("<expression>")
        self.indent_level += 1
        self.compileTerm()
        
        while self.tokenizer.hasMoreTokens() and self.tokenizer.tokenType() == "SYMBOL" and self.tokenizer.symbol() in {'+', '-', '*', '/', '&', '|', '<', '>', '='}:
            self.writeToken()  # operator
            self.tokenizer.advance()
            self.compileTerm()
        
        self.indent_level -= 1
        self.writeLine("</expression>")
    
    def compileTerm(self):
        self.writeLine("<term>")
        self.indent_level += 1
        token_type = self.tokenizer.tokenType()
        
        if token_type == "INT_CONST":
            self.writeToken()
            self.tokenizer.advance()
        elif token_type == "STRING_CONST":
            self.writeToken()
            self.tokenizer.advance()
        elif token_type == "KEYWORD" and self.tokenizer.keyword() in {"true", "false", "null", "this"}:
            self.writeToken()
            self.tokenizer.advance()
        elif token_type == "IDENTIFIER":
            next_token = self.tokenizer.tokens[self.tokenizer.current_token + 1] if (self.tokenizer.current_token + 1) < len(self.tokenizer.tokens) else None
            
            if next_token == '[':
                self.writeToken()  # varName
                self.tokenizer.advance()
                self.writeToken()  # '['
                self.tokenizer.advance()
                self.compileExpression()
                self.writeToken()  # ']'
                self.tokenizer.advance()
            elif next_token in {'(', '.'}:
                self.compileSubroutineCall()
            else:
                self.writeToken()  # varName
                self.tokenizer.advance()
        elif token_type == "SYMBOL" and self.tokenizer.symbol() == '(':
            self.writeToken()  # '('
            self.tokenizer.advance()
            self.compileExpression()
            self.writeToken()  # ')'
            self.tokenizer.advance()
        elif token_type == "SYMBOL" and self.tokenizer.symbol() in {'-', '~'}:
            self.writeToken()  # unaryOp
            self.tokenizer.advance()
            self.compileTerm()
        
        self.indent_level -= 1
        self.writeLine("</term>")

    def compileSubroutineCall(self):
        self.writeToken()  # subroutineName or className
        self.tokenizer.advance()
        
        if self.tokenizer.symbol() == '.':
            self.writeToken()  # '.'
            self.tokenizer.advance()
            self.writeToken()  # subroutineName
            self.tokenizer.advance()
        
        self.writeToken()  # '('
        self.tokenizer.advance()
        self.compileExpressionList()
        self.writeToken()  # ')'
        self.tokenizer.advance()

    def compileExpressionList(self):
        self.writeLine("<expressionList>")
        self.indent_level += 1
        
        if self.tokenizer.symbol() != ')':
            self.compileExpression()
            while self.tokenizer.hasMoreTokens() and self.tokenizer.symbol() == ',':
                self.writeToken()  # ','
                self.tokenizer.advance()
                self.compileExpression()
        
        self.indent_level -= 1
        self.writeLine("</expressionList>")

class Main:
    
    def __init__(self, input_path):
        self.input_path = input_path
        self.tokenizer = None
        self.compilation_engine = None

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
        tokens_output = file_path.replace('.jack', 'T.xml')
        parse_output = file_path.replace('.jack', '.xml')
        
        self.tokenizer = Tokenizer(file_path)
        self.tokenizer.tokenize()
        
        self.writeTokensXML(tokens_output)
        
        self.compilation_engine = CompilationEngine(self.tokenizer, parse_output)
        self.compilation_engine.compileClass()

    def writeTokensXML(self, output_file):
        self.tokenizer.current_token = 0
        
        with open(output_file, 'w') as f:
            f.write("<tokens>\n")
            while self.tokenizer.hasMoreTokens():
                token_type = self.tokenizer.tokenType()
                token = self.tokenizer.tokens[self.tokenizer.current_token]
                if token_type == "KEYWORD":
                    f.write(f"  <keyword> {token} </keyword>\n")
                elif token_type == "SYMBOL":
                    escaped = self.escape(token)
                    f.write(f"  <symbol> {escaped} </symbol>\n")
                elif token_type == "IDENTIFIER":
                    f.write(f"  <identifier> {token} </identifier>\n")
                elif token_type == "INT_CONST":
                    f.write(f"  <integerConstant> {token} </integerConstant>\n")
                elif token_type == "STRING_CONST":
                    f.write(f"  <stringConstant> {token[1:-1]} </stringConstant>\n")
                self.tokenizer.advance()
            f.write("</tokens>\n")
        
        self.tokenizer.current_token = 0

    def escape(self, token):
        if token == '&':
            return '&amp;'
        elif token == '<':
            return '&lt;'
        elif token == '>':
            return '&gt;'
        return token

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python JackAnalyzer.py <input_file_or_directory>")
        sys.exit(1)

    input_path = sys.argv[1]
    analyzer = Main(input_path)
    analyzer.analyze()