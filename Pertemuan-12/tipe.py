import sys
from lark import Lark, Transformer, v_args

GRAMMAR = r"""
start: statement+
?statement: declaration | assignment

declaration: TYPE NAME "=" expr ";"
assignment: NAME "=" expr ";"

?expr: expr "+" term   -> add
     | expr "-" term   -> sub
     | term
?term: term "*" factor -> mul
     | term "/" factor -> div
     | factor
?factor: INT           -> int_lit
       | FLOAT         -> float_lit
       | NAME          -> var
       | "(" expr ")"

TYPE.2: /(int|float)\b/
FLOAT.2: /\d+\.\d+/
INT: /\d+/
NAME: /[a-zA-Z_]\w*/

%import common.WS
%ignore WS
%ignore /#[^\n]*/
"""

@v_args(inline=True)
class TypeChecker(Transformer):
    def __init__(self):
        super().__init__()
        self.env = {}
        self.errors = []

    def int_lit(self, tok): return "int"
    def float_lit(self, tok): return "float"

    def var(self, tok):
        nama = str(tok)
        if nama not in self.env:
            self.errors.append(f"baris {tok.line}: variabel '{nama}' belum dideklarasikan")
            return "error"
        return self.env[nama]

    def _bin(self, a, b):
        if "error" in (a, b):
            return "error"
        return "float" if "float" in (a, b) else "int"

    def add(self, a, b): return self._bin(a, b)
    def sub(self, a, b): return self._bin(a, b)
    def mul(self, a, b): return self._bin(a, b)
    def div(self, a, b):
        r = self._bin(a, b)
        return "error" if r == "error" else "float"   # seperti Python: / selalu float

    def declaration(self, tipe, nama, t):
        tipe = str(tipe)
        if t != "error" and tipe == "int" and t == "float":
            self.errors.append(f"baris {nama.line}: '{nama}' bertipe int tapi diisi float")
        self.env[str(nama)] = tipe

    def assignment(self, nama, t):
        n = str(nama)
        if n not in self.env:
            self.errors.append(f"baris {nama.line}: variabel '{n}' belum dideklarasikan")
        elif t != "error" and self.env[n] == "int" and t == "float":
            self.errors.append(f"baris {nama.line}: '{n}' bertipe int tapi diisi float")

parser = Lark(GRAMMAR, parser="lalr", propagate_positions=True)
tree = parser.parse(open(sys.argv[1]).read())
print(tree.pretty())

tc = TypeChecker()
tc.transform(tree)
print("\n".join(tc.errors) if tc.errors else "Tidak ada error tipe")