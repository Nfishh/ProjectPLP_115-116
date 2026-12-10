# Laporan Praktikum Pertemuan 12
## Analisis Sintaks dengan Tree-sitter, Analisis Semantik Python, serta Implementasi DSL EBNF dan Interpreter Lark untuk Tipe Numerik (`int` dan `float`)

---

## 1. Pendahuluan

Pada praktikum mata kuliah **Programming Language Pragmatics (PLP)** pertemuan 12, dilakukan analisis program secara bertahap mulai dari tahap analisis sintaksis menggunakan **Tree-sitter**, analisis semantik pada kode sumber Python, hingga pembangunan **Domain Specific Language (DSL)** berbasis **EBNF** dan **Lark** untuk pemeriksaan tipe numerik `int` dan `float`.

Tujuan utama dari rangkaian latihan ini adalah:
1. Menjalankan parsing kode sumber Aplikasi Manajemen Order (`simple_order_management.py`) menggunakan Tree-sitter hingga terbentuk Concrete Syntax Tree (CST).
2. Mengamati struktur parse tree Tree-sitter, termasuk membandingkannya dengan hasil pengerjaan tertulis serta melihat bagaimana derivasi parameter objek terbentuk di CST.
3. Menggunakan Python Code Analyzer (`semantic_analyzer.py`) untuk mendeteksi kesalahan semantik terkait tipe dan scope.
4. Merancang grammar DSL menggunakan notasi EBNF serta mengimplementasikan parser Lark (LALR), Interpreter, Rule Evaluation Engine, Report Generator, dan integrasi pipeline untuk memeriksa tipe numerik `int` dan `float`, lalu membandingkan hasilnya dengan analyzer pada tahap nomor 3.

---

## 2. Source Code Aplikasi Manajemen Order

Studi kasus yang digunakan adalah berkas `Pertemuan-12/simple_order_management.py` (112 baris). Program ini terdiri atas tiga kelas (`Product`, `Order`, dan `OrderService`) serta dua fungsi tingkat modul (`calculate_bulk_price` dan `main`).

Di dalam kode tersebut terdapat beberapa anotasi tipe (`int`, `float`, `str`, `Order`, `Product`, `list`), operasi aritmetika numerik (`self.total += product.price * quantity`, `discount = self.total * percentage / 100`, `tax = self.total * tax_rate`, `total = total - discount`), serta beberapa kesalahan semantik yang sengaja disiapkan untuk diuji, antara lain:
- Baris 53: pemanggilan `order.calculate_tax("0.11")` mengirim `str` ke parameter `tax_rate: float`.
- Baris 59: akses `order.id` padahal class `Order` hanya memiliki atribut `customer`, `items`, dan `total`.
- Baris 74: variabel `order_status` digunakan pada dictionary di `generate_report()` sebelum dideklarasikan.
- Baris 89: operasi `"Total: " + total` menggabungkan `str` dan `float`, sekaligus dikembalikan oleh fungsi `calculate_bulk_price()` yang memiliki anotasi return `-> float`.

> `[SCREENSHOT: Cuplikan source code simple_order_management.py pada editor]`

---

## 3. Proses Parsing Menggunakan Tree-sitter

Proses parsing dilakukan menggunakan skrip `Pertemuan-12/parse_tree.py` dengan pustaka `tree_sitter` dan `tree_sitter_python`. Skrip membaca isi `simple_order_management.py` sebagai bytes, mem-parsingnya menjadi CST, lalu menyimpannya dalam dua format:
- `cst_output.txt` dalam bentuk S-expression satu baris.
- `cst_pretty.txt` dalam bentuk pohon bertingkat beserta nama *field*.

Hasil eksekusi `parse_tree.py`:

```text
=== TREE-SITTER PARSING RESULT ===
Root node: module
Source file: simple_order_management.py
CST S-expression: cst_output.txt
CST Hierarchical: cst_pretty.txt
Syntax errors found: 0

No syntax errors detected.

Parsing completed.
```

Berdasarkan hasil tersebut, seluruh kode `simple_order_management.py` valid secara sintaksis (`Syntax errors found: 0`) dengan node akar `module`. Hal ini menunjukkan bahwa kesalahan tipe dan scope pada kode tidak dapat dideteksi pada tahap parsing sintaks, melainkan harus diproses pada tahap analisis semantik berikutnya.

> `[SCREENSHOT: Terminal hasil eksekusi python parse_tree.py]`

---

## 4. Hasil dan Struktur CST

Pada berkas `cst_output.txt` dan `cst_pretty.txt`, struktur pohon berawal dari node `module`, yang menurunkan node `class_definition`, `function_definition`, dan `if_statement`. Setiap node memiliki *field* seperti `name:`, `parameters:`, `return_type:`, `body:`, `left:`, `right:`, `function:`, dan `arguments:`.

### Pengamatan Derivasi Parsing Parameter dari Objek

Jika dibandingkan dengan penulisan derivasi secara manual/tertulis, pada CST Tree-sitter parameter fungsi dan pemanggilan method objek diturunkan secara terstruktur sebagai berikut:

1. **Pada definisi parameter bertipe objek**, misalnya `def add_item(self, product: Product, quantity: int):` di dalam `class Order` (terlihat pada `cst_pretty.txt` baris 95–104):
   ```text
   function_definition
       name: identifier ("add_item")
       parameters:
           identifier ("self")
           typed_parameter
               identifier ("product")
               type:
                   identifier ("Product")
           typed_parameter
               identifier ("quantity")
               type:
                   identifier ("int")
   ```
   Parameter `self` diparsing sebagai `identifier`, sedangkan `product: Product` diparsing menjadi `typed_parameter` yang memiliki child `identifier` (`product`) dan field `type:` berisi `identifier` (`Product`).

2. **Pada pemanggilan method dari sebuah objek**, misalnya `order.add_item(product1, 1)` atau `order.calculate_tax("0.11")`, node `call` di CST diturunkan menjadi:
   ```text
   call
       function: (attribute object: (identifier) attribute: (identifier))
       arguments: (argument_list (identifier) (integer))
   ```
   Terlihat bahwa ekspresi `order.add_item` tidak langsung berupa satu identifier, melainkan node `attribute` dengan field `object:` (`order`) dan `attribute:` (`add_item`), sedangkan parameter aktualnya berada di dalam `argument_list`.

> `[SCREENSHOT: Cuplikan isi cst_pretty.txt yang memperlihatkan typed_parameter dan call attribute]`

---

## 5. Analisis Semantik Python

Tahap analisis semantik pada praktikum sebelumnya dilakukan dengan menjalankan `Pertemuan-12/semantic_analyzer.py`. Program ini menelusuri CST hasil Tree-sitter untuk mengumpulkan daftar atribut class, signature method, tipe elemen `self.orders` (`Order`), lalu melakukan pemeriksaan scope, atribut, tipe argumen method, operasi `+`, dan tipe nilai `return`.

Hasil eksekusi `semantic_analyzer.py`:

```text
=== PYTHON SEMANTIC ANALYZER ===
Source: simple_order_management.py
CST Root: module

=== CLASS INFORMATION ===

Class: Product
Attributes: ['name', 'price', 'product_id']
Methods: ['__init__']
List elements: {}

Class: Order
Attributes: ['customer', 'items', 'total']
Methods: ['__init__', 'add_item', 'apply_discount', 'calculate_tax']
List elements: {}

Class: OrderService
Attributes: ['orders']
Methods: ['__init__', 'create_order', 'find_order', 'generate_report', 'process_order']
List elements: {'orders': 'Order'}

=== SEMANTIC ERRORS ===
[TYPE ERROR] process_order(): method 'calculate_tax' mengharapkan 'float', menerima 'str' (baris 53)
[ATTRIBUTE ERROR] find_order(): 'id' tidak ditemukan pada class 'Order' (baris 59)
[SCOPE ERROR] generate_report(): 'order_status' belum dideklarasikan (baris 74)
[TYPE ERROR] Operasi '+' tidak sesuai: 'str' + 'float' (baris 89)
[RETURN TYPE ERROR] calculate_bulk_price(): mengharapkan 'float', menghasilkan 'str' (baris 89)

Total findings: 5
```

Analyzer tersebut berhasil menemukan 5 kesalahan semantik secara akurat sesuai dengan isi `simple_order_management.py`.

> `[SCREENSHOT: Terminal hasil eksekusi python semantic_analyzer.py dengan 5 temuan]`

---

## 6. Perancangan Grammar DSL menggunakan EBNF

Sebelum menulis grammar Lark, dirancang terlebih dahulu bahasa DSL sederhana dalam notasi **EBNF (Extended Backus-Naur Form)** yang difokuskan pada pemeriksaan tipe numerik `int` dan `float`, sesuai dengan referensi awal (`tipe.py` dan `uji.dsl`) serta arsitektur pipeline:

```ebnf
program           = statement , { statement } ;

statement         = declaration
                  | assignment
                  | expect_stmt
                  | check_python_stmt ;

declaration       = type , identifier , "=" , expr , ";" ;
assignment        = identifier , "=" , expr , ";" ;
expect_stmt       = "expect" , identifier , ":" , type , ";" ;
check_python_stmt = "check" , "python" , py_target , ";" ;
py_target         = "calls" | "assignments" | "operations" | "returns" | "all" ;

expr              = term , { ( "+" | "-" ) , term } ;
term              = factor , { ( "*" | "/" ) , factor } ;
factor            = [ "+" | "-" ] , primary ;
primary           = int_literal
                  | float_literal
                  | identifier
                  | "(" , expr , ")" ;

type              = "int" | "float" ;
identifier        = letter_or_underscore , { letter_or_underscore | digit } ;
int_literal       = digit , { digit } ;
float_literal     = digit , { digit } , "." , digit , { digit } ;
```

Komponen grammar EBNF:
- **Terminal**: `"int"`, `"float"`, `"expect"`, `"check"`, `"python"`, `"calls"`, `"assignments"`, `"operations"`, `"returns"`, `"all"`, operator `+`, `-`, `*`, `/`, tanda baca `=`, `:`, `;`, `(`, `)`, serta pola leksikal `identifier`, `int_literal`, dan `float_literal`.
- **Nonterminal**: `program`, `statement`, `declaration`, `assignment`, `expect_stmt`, `check_python_stmt`, `py_target`, `expr`, `term`, `factor`, `primary`, dan `type`.
- **Production**: aturan pendefinisian struktur bahasa, misalnya `declaration = type , identifier , "=" , expr , ";" ;`.
- **Alternation (`|`)**: pemilihan salah satu kemungkinan produksi, misalnya `statement` bisa berupa `declaration`, `assignment`, `expect_stmt`, atau `check_python_stmt`.
- **Repetition (`{ ... }`) & Opsional (`[ ... ]`)**: `{ statement }` untuk satu atau lebih statement berulang, `{ ("+" | "-") , term }` untuk ekspresi penjumlahan/pengurangan bertingkat, dan `[ "+" | "-" ]` untuk tanda unary opsional.

### Aturan Kompatibilitas Tipe Numerik
1. `int (+, -, *) int` menghasilkan `int`.
2. `int (+, -, *) float`, `float (+, -, *) int`, dan `float (+, -, *) float` menghasilkan `float`.
3. Operasi pembagian `/` selalu menghasilkan `float` (mengikuti perilaku pembagian Python `/`).
4. Nilai `int` boleh dimasukkan ke variabel `float` (konversi numerik implisit / *widening*).
5. Nilai `float` **tidak** boleh dimasukkan ke variabel `int` tanpa konversi eksplisit (`FAIL`).
6. Variabel wajib dideklarasikan sebelum dipakai dalam assignment, ekspresi, ataupun `expect`.

> `[SCREENSHOT: Rancangan grammar EBNF dan isi file dsl_code_analyzer/dsl/grammar.lark]`

---

## 7. Implementasi Parser Lark

Grammar EBNF diterjemahkan ke file terpisah `dsl_code_analyzer/dsl/grammar.lark`:

```lark
start: statement+

?statement: declaration
          | assignment
          | expect_stmt
          | check_python_stmt

declaration: TYPE NAME "=" expr ";"
assignment: NAME "=" expr ";"
expect_stmt: "expect" NAME ":" TYPE ";"
check_python_stmt: "check" "python" py_target ";"

!py_target: "calls"
          | "assignments"
          | "operations"
          | "returns"
          | "all"

?expr: expr "+" term   -> add
     | expr "-" term   -> sub
     | term

?term: term "*" factor -> mul
     | term "/" factor -> div
     | factor

?factor: "-" factor    -> neg
       | "+" factor    -> pos
       | INT           -> int_lit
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
```

Parser diimplementasikan pada `dsl_code_analyzer/dsl/parser.py` menggunakan `Lark(grammar_text, parser="lalr", propagate_positions=True)`:
- Prioritas operator diatur melalui hierarki `expr` (`+`, `-`) -> `term` (`*`, `/`) -> `factor` (unary `-`/`+`, literal, identifier, tanda kurung).
- `TYPE.2` memastikan kata `int`/`float` diprioritaskan di atas `NAME` dengan batas kata `\b`.
- `FLOAT.2` memastikan angka desimal seperti `2.5` dikenali sebagai `FLOAT` sebelum `INT`.
- Kesalahan sintaks DSL (`UnexpectedInput` / `LarkError`) ditangkap menjadi objek `DslSyntaxError` berisi nomor baris, kolom, pesan error, dan konteks baris agar tidak menyebabkan program berhenti mendadak (*crash*).

---

## 8. Pembentukan Parse Tree DSL

Ketika parser Lark memproses file `.dsl`, ia menghasilkan parse tree yang dicetak menggunakan `tree.pretty()`. Contoh hasil parse tree untuk `Pertemuan-12/uji.dsl`:

```text
start
  declaration
    int
    a
    int_lit	10
  declaration
    float
    b
    float_lit	2.5
  declaration
    int
    c
    add
      var	a
      var	b
  declaration
    float
    d
    div
      var	a
      int_lit	2
  assignment
    e
    int_lit	3
```

Dari pohon di atas terlihat bahwa setiap baris pada file `.dsl` sudah terstruktur menjadi cabang `declaration` atau `assignment`, dan ekspresi aritmetika seperti `a + b` dan `a / 2` langsung membentuk sub-pohon `add` dan `div` sesuai prioritas operator pada grammar.

> `[SCREENSHOT: Output parse tree DSL menggunakan tree.pretty() di terminal]`

---

## 9. Implementasi Interpreter

Interpreter dibangun di `dsl_code_analyzer/dsl/interpreter.py` dengan kelas `DslInterpreter(Transformer)`. Berbeda dari implementasi awal teman (`tipe.py`) yang langsung memeriksa error di dalam `Transformer`, di sini tanggung jawab dipisahkan:
- `DslInterpreter` hanya membaca node parse tree hasil Lark (`int_lit`, `float_lit`, `var`, `neg`, `pos`, `add`, `sub`, `mul`, `div`, `declaration`, `assignment`, `expect_stmt`, `check_python_stmt`) beserta posisi baris (`tok.line`).
- Setiap node diubah menjadi representasi AST ekspresi (`IntLiteral`, `FloatLiteral`, `VarRef`, `UnaryOp`, `BinaryOp`) dan daftar instruksi terstruktur (`DeclareVarInstr`, `AssignVarInstr`, `ExpectVarInstr`, `CheckPythonInstr`).

---

## 10. Rule Evaluation Engine

Evaluator diimplementasikan secara terpisah pada `dsl_code_analyzer/evaluator/engine.py` dalam kelas `RuleEvaluationEngine`. Evaluator menerima dua masukan:
1. Daftar `Instruction` dari `DslInterpreter`.
2. `ProgramInfo` (opsional) dari `treesitter/extractor.py`.

Fungsi utama evaluator:
- Mengelola `symbol_table` (`dict[str, str]`) untuk menyimpan nama dan tipe variabel DSL yang sudah dideklarasikan.
- Memeriksa scope pada assignment, penggunaan variabel dalam ekspresi, `expect`, maupun deklarasi ulang variabel yang sudah ada.
- Mengevaluasi tipe ekspresi aritmetika secara rekursif dan memeriksa kecocokan target vs nilai melalui fungsi `check_numeric_compatibility(expected_type, actual_type)`.
- Menjalankan pemeriksaan aturan `check python <target>;` terhadap data `program_info` hasil ekstraksi CST Python (pemanggilan parameter numerik, assignment, operasi aritmetika, dan tipe kembalian fungsi numerik).

> `[SCREENSHOT: Output evaluasi aturan dan Symbol Table DSL di terminal]`

---

## 11. Report Generator

Report Generator berada pada `dsl_code_analyzer/reports/result.py`. Setiap pemeriksaan menghasilkan objek `Finding` dengan atribut `line`, `check_type`, `status` (`PASS`, `FAIL`, atau `ERROR`), `message`, `expected_type`, `actual_type`, dan `source`.

`format_report()` menyusun laporan akhir yang berisi:
- Nama file DSL dan file Python yang dianalisis.
- Status akhir keseluruhan (`ERROR` jika ada error parsing/pipeline, `FAIL` jika ada pelanggaran aturan, `PASS` jika seluruh pemeriksaan lolos).
- Daftar seluruh temuan bernomor urut lengkap dengan `Expected` dan `Found`.
- Ringkasan hitungan `PASS`, `FAIL`, `ERROR`, total pemeriksaan, serta isi `Symbol Table DSL`.

> `[SCREENSHOT: Laporan akhir PASS, FAIL, dan ERROR pada terminal]`

---

## 12. Integrasi Pipeline

Arsitektur pipeline di `dsl_code_analyzer/main.py` menghubungkan dua jalur sekaligus:

1. **Jalur A — Source Code Python (`treesitter/parser.py` & `treesitter/extractor.py`)**:
   - Membaca file Python (default: `simple_order_management.py`).
   - Mem-parsing source code menggunakan Tree-sitter Python menjadi CST.
   - Menelusuri CST untuk mengekstrak `program_info` yang berfokus pada entitas numerik `int` dan `float` (`numeric_calls`, `numeric_assignments`, `numeric_operations`, `numeric_returns`).
2. **Jalur B — DSL (`dsl/grammar.lark`, `dsl/parser.py`, & `dsl/interpreter.py`)**:
   - Membaca file `.dsl`.
   - Mem-parsing teks DSL menggunakan Lark LALR menjadi parse tree.
   - Menjalankan `DslInterpreter` untuk menghasilkan daftar instruksi/aturan.
3. **Tahap Evaluasi & Pelaporan (`evaluator/engine.py` & `reports/result.py`)**:
   - Memasukkan `program_info` dan daftar instruksi DSL ke `RuleEvaluationEngine`.
   - Jika DSL hanya berisi deklarasi/assignment/expect, evaluator memeriksa aturan numerik pada DSL tersebut.
   - Jika DSL berisi perintah `check python all;` (atau `calls`, `assignments`, `operations`, `returns`), evaluator menggunakan `program_info` dari Tree-sitter CST untuk memeriksa tipe numerik di kode Python.

**Catatan mengenai implementasi awal teman (`tipe.py` dan `uji.dsl`)**:
- Implementasi awal teman di `Pertemuan-12/tipe.py` hanya mengevaluasi skrip DSL itu sendiri (`uji.dsl`) dan belum membaca CST Python sama sekali.
- Pada proyek terintegrasi `dsl_code_analyzer/`, keterbatasan tersebut telah diatasi dengan tetap mempertahankan `tipe.py` dan `uji.dsl` sebagai file referensi awal tanpa diubah, sementara pipeline baru dapat menguji skrip DSL murni maupun memeriksa informasi numerik dari CST Python secara nyata.

---

## 13. Hasil Pengujian

Pengujian dijalankan melalui `dsl_code_analyzer/run_tests.py` dan `dsl_code_analyzer/main.py` menggunakan `.venv\Scripts\python.exe`. Seluruh 9 skenario pengujian berjalan dan menghasilkan output aktual berikut:

1. **Skenario Valid (`test_01_valid_numeric.dsl`) — mencakup skenario 1, 2, 3, 4, 5, 7**:
   - Menguji deklarasi `int` & `float`, operasi `int + int`, `int + float`, `float + float`, assignment `int` ke `float`, pembagian `/`, unary `-`, prioritas operator, tanda kurung, dan `expect`.
   - Hasil: `Status Akhir: PASS` (`PASS=19, FAIL=0, ERROR=0, Total=19`).
2. **Assignment `float` ke `int` (`test_02_float_to_int.dsl`) — skenario 6**:
   - Mendeteksi 4 `FAIL` pada `int salah_literal = 3.14;`, `int salah_ekspresi = (a + b);`, `a = b;`, dan `a = (7 / 2);`.
   - Hasil: `Status Akhir: FAIL` (`PASS=2, FAIL=4, ERROR=0, Total=6`).
3. **Variabel Belum Dideklarasikan (`test_03_undeclared_var.dsl`) — skenario 8**:
   - Mendeteksi `FAIL` (`SCOPE`) pada `belum_ada = 10;`, penggunaan `variabel_asing` pada `int hasil = a + variabel_asing;`, dan `expect variabel_asing : int;`.
   - Hasil: `Status Akhir: FAIL` (`PASS=1, FAIL=4, ERROR=0, Total=5`).
4. **Operasi Tipe Tidak Sesuai + Python CST (`test_04_type_mismatch_ops.dsl` + `simple_order_management.py`) — skenario 9**:
   - Pada DSL mendeteksi `int rata = (qty / 2);`, `int skor = ((qty + rate) * 2);`, dan `expect nilai : int;` (`float` vs `int`).
   - Pada `simple_order_management.py` baris 89 mendeteksi `FAIL` operasi `"Total: " + total` (`str + float`).
   - Hasil: `Status Akhir: FAIL` (`PASS=10, FAIL=4, ERROR=0, Total=14`).
5. **Kesalahan Sintaks DSL (`test_05_syntax_error.dsl`) — skenario 10**:
   - Lark mendeteksi titik koma yang hilang dan operator `+` tanpa operand pada baris 3 kolom 1.
   - Hasil: `Status Akhir: ERROR` (`PASS=0, FAIL=0, ERROR=1, Total=1`).
6. **Kompatibilitas Input Awal Teman (`../uji.dsl`)**:
   - Mendeteksi 2 `FAIL`: baris 3 (`int c = (a + b);`) dan baris 5 (`e = 3;` undeclared).
   - Hasil: `Status Akhir: FAIL` (`PASS=3, FAIL=2, ERROR=0, Total=5`).
7. **Pengujian End-to-End (`simple_order_management.py` + `assignment.dsl`)**:
   - Jalur A mengekstrak `3` class, `2` top function, `12` numeric assignment, `8` numeric operation, `9` numeric call, dan `3` numeric return dengan `0` syntax error Python.
   - Jalur B mem-parsing dan mengevaluasi aturan DSL serta `check python all;`.
   - Hasil: `Status Akhir: FAIL` (`PASS=34, FAIL=3, ERROR=0, Total=37`).
   - Ketiga `FAIL` berasal dari `simple_order_management.py`:
     - Baris 53 (`PYTHON_CALL`): `calculate_tax("0.11")` mengharapkan `float`, menerima `str`.
     - Baris 89 (`PYTHON_OPERATION`): `"Total: " + total` (`str + float`).
     - Baris 89 (`PYTHON_RETURN`): `calculate_bulk_price()` mengharapkan `float`, menerima `error`.
8. **Pengujian End-to-End Tambahan (`student_code.py` + `python_numeric_check.dsl`)**:
   - Mendeteksi 2 `FAIL`: baris 13 (`rata: int = (nilai_a + nilai_b) / 2` -> `float` masuk ke `int`) dan baris 19 (`hitung_total_harga("12500", 2)` -> `str` ke `float`).
   - Hasil: `Status Akhir: FAIL` (`PASS=14, FAIL=2, ERROR=0, Total=16`).
9. **Pengujian Pipeline Tanpa Source Python saat `check python all;`**:
   - Menghasilkan status `ERROR` (`PIPELINE`) karena `program_info` tidak tersedia.

> `[SCREENSHOT: Hasil pengujian lengkap python dsl_code_analyzer/run_tests.py dan pengujian end-to-end main.py]`

---

## 14. Perbandingan Hasil Nomor 3 dan 4

| Aspek Perbandingan | Nomor 3: Python Semantic Analyzer (`semantic_analyzer.py`) | Nomor 4: DSL Interpreter Lark (`dsl_code_analyzer` + `tipe.py`) |
| --- | --- | --- |
| **1. Tujuan pemeriksaan** | Memeriksa semantik umum kode Python pada Aplikasi Manajemen Order (scope, atribut class, argumen method, operasi `+`, dan tipe return). | Memeriksa aturan kompatibilitas tipe numerik `int` dan `float` pada program DSL sekaligus memeriksa bagian numerik dari `program_info` CST Python. |
| **2. Input yang dianalisis** | File kode sumber Python (`simple_order_management.py`). | Versi awal teman (`tipe.py`): hanya file `.dsl`. Pipeline terintegrasi (`dsl_code_analyzer`): dua input, yaitu file `.dsl` (aturan/skrip DSL) dan file Python (`simple_order_management.py` / `student_code.py`). |
| **3. Metode parsing** | Menggunakan parser **Tree-sitter** (`tree_sitter_python`). | Menggunakan parser **Lark (LALR)** untuk file `.dsl`, dipadukan dengan **Tree-sitter** pada Jalur A untuk mengekstrak `program_info` Python. |
| **4. Struktur hasil parsing** | Menghasilkan **Concrete Syntax Tree (CST)** Python dengan root `module`, berisi node sintaks Python dan nama field (`function_definition`, `typed_parameter`, `attribute`, dll.). | Lark menghasilkan **parse tree DSL** dengan root `start` berdasarkan grammar `grammar.lark` (`declaration`, `assignment`, `add`, `div`, `expect_stmt`, `check_python_stmt`). |
| **5. Cara pemeriksaan tipe** | Menginferensikan tipe dari CST Python (`str`, `int`, `float`, `bool`, nama class), mengecek kompatibilitas argumen (`int -> float` diizinkan), `+` pada `str` vs numerik, dan tipe return fungsi. | Menginferensikan tipe ekspresi DSL secara rekursif (`int`, `float`, `/` selalu `float`), menerapkan kompatibilitas ketat (`int -> float` `PASS`, `float -> int` `FAIL`), serta mengevaluasi bagian numerik dari `program_info` CST Python. |
| **6. Cara pemeriksaan scope** | Memeriksa deklarasi parameter, assignment, variabel loop `for`, dan secara khusus memeriksa nilai pada `pair` dictionary (sehingga menangkap `order_status` di baris 74). | Pada DSL: mencatat variabel ke `symbol_table` dan menolak pemakaian/assignment/ekspresi/`expect` variabel yang belum dideklarasikan serta redeclaration. Pada Python CST: tidak memeriksa key dictionary non-numerik seperti `order_status`. |
| **7. Jenis kesalahan yang ditemukan** | `TYPE ERROR` argumen method, `ATTRIBUTE ERROR` atribut class (`order.id`), `SCOPE ERROR` variabel (`order_status`), `TYPE ERROR` operasi `str + float`, dan `RETURN TYPE ERROR`. | Pada DSL: `float` ke `int`, variabel belum dideklarasikan, redeclaration, ketidakcocokan `expect`, serta `DSL_SYNTAX` (`ERROR`). Pada integrasi Python CST: `PYTHON_CALL`, `PYTHON_ASSIGNMENT` beranotasi (mis. `rata: int = ... / 2`), `PYTHON_OPERATION` (`str + float`), dan `PYTHON_RETURN`. |
| **8. Kelebihan & keterbatasan** | **Kelebihan**: langsung memahami konstruksi OOP Python (`class`, `self`, atribut, elemen list) sehingga menemukan 5 error lintas jenis. **Keterbatasan**: aturan tertanam kaku di kode Python, belum menangani anotasi tipe assignment lokal (`x: int = 2.5`) atau `unary_operator`, dan output belum diklasifikasi `PASS`/`FAIL`/`ERROR`. | **Kelebihan**: grammar deklaratif mudah diubah (EBNF -> `.lark`), memisahkan parser–interpreter–evaluator–reporter, mendeteksi assignment beranotasi `int` yang diisi `float`, dan melaporkan `PASS`/`FAIL`/`ERROR`. **Keterbatasan**: versi awal (`tipe.py`) tidak membaca kode Python sama sekali; versi terintegrasi pun hanya berfokus pada tipe numerik sehingga tidak mendeteksi `AttributeError` (`order.id`) maupun `ScopeError` dict (`order_status`). |
| **9. Hasil pengujian pada `simple_order_management.py`** | Menemukan **5 temuan** (baris 53 `calculate_tax("0.11")`, baris 59 `order.id`, baris 74 `order_status`, baris 89 `"Total: " + total`, dan baris 89 return `str` pada `-> float`). | Menemukan **3 `FAIL` numerik** pada `simple_order_management.py` (baris 53 `calculate_tax("0.11")`, baris 89 `"Total: " + total`, dan baris 89 return error pada `-> float`) serta memvalidasi **28 pemeriksaan numerik lain (`PASS`)** (ditambah `6 PASS` pada pernyataan DSL di `assignment.dsl`, total `PASS=34, FAIL=3`). |

### Catatan Kritis Perbandingan
Tree-sitter membentuk CST Python dari grammar bahasa Python, sedangkan Lark membentuk parse tree dari grammar DSL yang kita rancang sendiri. Selain itu, DSL awal buatan teman (`tipe.py`) **hanya memeriksa input program DSL sendiri**, belum membaca CST Python. Pada proyek `dsl_code_analyzer`, analisis terhadap source code Python benar-benar tercapai karena Jalur A mengekstrak `program_info` dari CST Tree-sitter lalu menyerahkannya ke `RuleEvaluationEngine` bersama aturan `check python` dari DSL.

---

## 15. Kesimpulan

1. Tree-sitter berhasil mem-parsing `simple_order_management.py` dengan `0` kesalahan sintaks dan menghasilkan CST berakar `module` yang memperlihatkan struktur derivasi parameter bertipe objek secara jelas.
2. `semantic_analyzer.py` (Nomor 3) berhasil mengidentifikasi 5 kesalahan semantik (tipe argumen, atribut objek tidak ada, scope variabel di dictionary, operasi `str + float`, dan return type).
3. Grammar DSL berbasis EBNF untuk tipe numerik `int` dan `float` berhasil dirancang dan diimplementasikan ke dalam `grammar.lark` menggunakan parser Lark LALR, lengkap dengan `DslInterpreter`, `RuleEvaluationEngine`, `Report Generator` (`PASS`/`FAIL`/`ERROR`), dan integrasi dengan Tree-sitter CST.
4. Seluruh 9 kasus uji pada `run_tests.py` berjalan sesuai aturan kompatibilitas tipe numerik yang ditetapkan, termasuk mendeteksi `float` yang masuk ke `int`, penggunaan variabel sebelum deklarasi, operasi tidak valid, maupun syntax error DSL.
5. Perbandingan menunjukkan bahwa `semantic_analyzer.py` lebih luas untuk semantik OOP Python secara umum, sedangkan pipeline DSL Lark unggul dalam pemisahan arsitektur aturan (EBNF -> parser -> interpreter -> evaluator -> reporter), pelaporan terstruktur `PASS`/`FAIL`/`ERROR`, serta ketelitian aturan konversi numerik `int` dan `float`.
