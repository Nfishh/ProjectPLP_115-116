# DSL-Based Automated Python Code Analyzer (Tipe Numerik `int` dan `float`)

Proyek ini merupakan implementasi latihan **Pertemuan 12** mata kuliah **Programming Language Pragmatics (PLP)** yang membangun grammar DSL menggunakan **EBNF**, parser **Lark (LALR)**, **Interpreter (`Transformer`)**, **Rule Evaluation Engine**, **Report Generator**, serta integrasi pipeline dengan **Tree-sitter CST** untuk analisis tipe numerik `int` dan `float`.

---

## 1. Tujuan Program

1. Menyediakan Domain Specific Language (DSL) sederhana untuk mendefinisikan dan memeriksa aturan kompatibilitas tipe numerik `int` dan `float`, deklarasi variabel, assignment, ekspresi aritmetika (`+`, `-`, `*`, `/`), serta pemeriksaan ekspektasi tipe (`expect`).
2. Mengintegrasikan **Jalur A (Source Code Python -> Tree-sitter CST -> `program_info`)** dan **Jalur B (File DSL -> Lark LALR -> Parse Tree -> Interpreter)** ke dalam **Rule Evaluation Engine**.
3. Menghasilkan laporan analisis terstruktur dengan status **`PASS`**, **`FAIL`**, dan **`ERROR`** beserta ringkasan jumlah temuan dan tabel simbol DSL.
4. Menyediakan pembanding nyata terhadap `semantic_analyzer.py` dari praktikum sebelumnya tanpa mengubah atau menimpa berkas praktikum lama.

---

## 2. Struktur Direktori

```text
Pertemuan-12/
│
├── simple_order_management.py        # Source code studi kasus (praktikum sebelumnya)
├── parse_tree.py                     # Parser Tree-sitter praktikum sebelumnya
├── cst_output.txt                    # Output CST S-expression (praktikum sebelumnya)
├── cst_pretty.txt                    # Output CST bertingkat (praktikum sebelumnya)
├── semantic_analyzer.py              # Semantic analyzer Tree-sitter (praktikum sebelumnya)
├── tipe.py                           # Implementasi awal DSL teman (referensi, tidak diubah)
├── uji.dsl                           # Input uji DSL awal teman (referensi, tidak diubah)
├── README.md                         # Dokumentasi proyek ini
├── LAPORAN_PRAKTIKUM.md              # Bahan laporan praktikum lengkap (Bab 1 - 15)
│
└── dsl_code_analyzer/
    ├── main.py                       # Entry point pipeline terintegrasi
    ├── run_tests.py                  # Runner pengujian end-to-end (9 kasus uji)
    ├── requirements.txt              # Daftar dependensi Python
    │
    ├── source/
    │   └── student_code.py           # Contoh kode Python numerik untuk pengujian tambahan
    │
    ├── treesitter/
    │   ├── parser.py                 # Parser Tree-sitter Python & deteksi syntax error
    │   └── extractor.py              # Traversal CST & ekstraksi informasi numerik (program_info)
    │
    ├── dsl/
    │   ├── grammar.lark              # Grammar DSL dalam sintaks Lark (terpisah dari kode Python)
    │   ├── parser.py                 # Parser Lark LALR + tree.pretty() + error handler
    │   └── interpreter.py            # Transformer Lark -> representasi AST/instruksi
    │
    ├── rules/
    │   ├── assignment.dsl            # Aturan DSL default + integrasi `check python all;`
    │   ├── python_numeric_check.dsl  # Aturan khusus pemeriksaan Python CST (`check python all;`)
    │   ├── test_01_valid_numeric.dsl # Uji skenario valid (1, 2, 3, 4, 5, 7)
    │   ├── test_02_float_to_int.dsl  # Uji skenario 6: assignment float ke int (FAIL)
    │   ├── test_03_undeclared_var.dsl# Uji skenario 8: variabel belum dideklarasikan (FAIL)
    │   ├── test_04_type_mismatch_ops.dsl # Uji skenario 9: operasi tipe tidak sesuai (FAIL)
    │   └── test_05_syntax_error.dsl  # Uji skenario 10: syntax error DSL (ERROR)
    │
    ├── evaluator/
    │   └── engine.py                 # Rule Evaluation Engine & tabel kompatibilitas numerik
    │
    └── reports/
        └── result.py                 # Generator laporan PASS / FAIL / ERROR
```

---

## 3. Dependency yang Dibutuhkan

Daftar dependency tercatat di `dsl_code_analyzer/requirements.txt`:

- Python `3.12` (atau `3.10+`)
- `tree-sitter>=0.25.0` (terpasang di `.venv`: `0.26.1`)
- `tree-sitter-python>=0.25.0` (terpasang di `.venv`: `0.25.0`)
- `lark>=1.1.9` (terpasang di `.venv`: `1.3.1`)

---

## 4. Cara Instalasi

Jalankan dari root workspace `ProjectPLP_115-116` menggunakan PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r Pertemuan-12\dsl_code_analyzer\requirements.txt
```

---

## 5. Cara Menjalankan Program

Dari root workspace (`C:\Users\Nafis\ProjectPLP_115-116`):

1. **Menjalankan pipeline terintegrasi default** (`simple_order_management.py` + `rules/assignment.dsl`):
   ```powershell
   .\.venv\Scripts\python.exe Pertemuan-12\dsl_code_analyzer\main.py
   ```

2. **Menjalankan analisis khusus file Python dengan aturan `check python all;`**:
   ```powershell
   .\.venv\Scripts\python.exe Pertemuan-12\dsl_code_analyzer\main.py --source Pertemuan-12\simple_order_management.py --dsl Pertemuan-12\dsl_code_analyzer\rules\python_numeric_check.dsl
   ```

3. **Menjalankan mode DSL standalone (misalnya menguji file `uji.dsl` atau skenario uji lain tanpa Python source)**:
   ```powershell
   .\.venv\Scripts\python.exe Pertemuan-12\dsl_code_analyzer\main.py --no-python --dsl Pertemuan-12\uji.dsl
   ```

4. **Menampilkan temuan `FAIL` dan `ERROR` saja**:
   ```powershell
   .\.venv\Scripts\python.exe Pertemuan-12\dsl_code_analyzer\main.py --errors-only --hide-tree
   ```

5. **Menjalankan seluruh pengujian otomatis end-to-end**:
   ```powershell
   .\.venv\Scripts\python.exe Pertemuan-12\dsl_code_analyzer\run_tests.py
   ```

---

## 6. Penjelasan Grammar EBNF

Grammar DSL dirancang terlebih dahulu dalam notasi EBNF standar:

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

Penjelasan unsur grammar:
- **Terminal**: token akhir berupa kata kunci (`"int"`, `"float"`, `"expect"`, `"check"`, `"python"`, `"calls"`, `"assignments"`, `"operations"`, `"returns"`, `"all"`), operator (`"+"`, `"-"`, `"*"`, `"/"`), tanda baca (`"="`, `":"`, `";"`, `"("`, `")"`), serta token `identifier`, `int_literal`, dan `float_literal`.
- **Nonterminal**: simbol aturan yang dijabarkan lebih lanjut, yaitu `program`, `statement`, `declaration`, `assignment`, `expect_stmt`, `check_python_stmt`, `py_target`, `expr`, `term`, `factor`, `primary`, dan `type`.
- **Production**: aturan penurunan dari simbol kiri ke kanan (`= ... ;`), misalnya `declaration = type , identifier , "=" , expr , ";" ;`.
- **Alternation (`|`)**: pemilihan cabang produksi, misalnya `statement` dapat berupa `declaration`, `assignment`, `expect_stmt`, atau `check_python_stmt`.
- **Repetition (`{ ... }`)**: pengulangan nol kali atau lebih, misalnya `{ statement }` setelah `statement` pertama menghasilkan minimal 1 pernyataan (`statement+` di Lark), serta `{ ("+" | "-") , term }` untuk ekspresi penjumlahan/pengurangan beruntun.

---

## 7. Penjelasan Komponen Pipeline

### a. Parser Lark (`dsl_code_analyzer/dsl/grammar.lark` & `dsl/parser.py`)
- Grammar dipisah ke file `dsl/grammar.lark` dan dimuat oleh `build_dsl_parser()` menggunakan `Lark(grammar_text, parser="lalr", propagate_positions=True)`.
- Prioritas lexer `TYPE.2` dan `FLOAT.2` mencegah `int`/`float` terbaca sebagai `NAME`, serta mencegah `2.5` terpecah menjadi `INT` dan titik.
- Aturan `expr` (`+`, `-`) berada di tingkat presedensi lebih rendah daripada `term` (`*`, `/`), dan `factor` menangani tanda kurung `(...)` serta operator unary `-`/`+`.
- `parse_dsl_text()` dan `parse_dsl_file()` menghasilkan parse tree sekaligus output `tree.pretty()`, dan menangkap `UnexpectedInput` / `LarkError` menjadi `DslSyntaxError` agar error sintaks dilaporkan sebagai status `ERROR`.

### b. Interpreter (`dsl_code_analyzer/dsl/interpreter.py`)
- `DslInterpreter(Transformer)` berjalan pada parse tree Lark.
- Interpreter tidak mengevaluasi tipe atau menyimpan error secara langsung; tugasnya menerjemahkan node parse tree menjadi objek AST ekspresi (`IntLiteral`, `FloatLiteral`, `VarRef`, `UnaryOp`, `BinaryOp`) dan instruksi (`DeclareVarInstr`, `AssignVarInstr`, `ExpectVarInstr`, `CheckPythonInstr`) lengkap dengan nomor baris.

### c. Tree-sitter CST Extractor (`dsl_code_analyzer/treesitter/parser.py` & `extractor.py`)
- `parse_python_file()` mem-parsing kode Python menjadi CST dengan `tree_sitter_python`.
- `extract_program_info()` menelusuri CST untuk mengumpulkan `ClassInfo`, `MethodSignature`, `NumericAssignment`, `NumericOperation`, `NumericCallArg`, dan `NumericReturn` ke dalam `ProgramInfo`.

### d. Rule Evaluation Engine (`dsl_code_analyzer/evaluator/engine.py`)
- `RuleEvaluationEngine` menyimpan `symbol_table` variabel DSL serta mengevaluasi seluruh instruksi dari Interpreter dan `program_info` dari Tree-sitter.
- Aturan kompatibilitas numerik:
  - `int op int` -> `int` (kecuali `/`)
  - `int op float` / `float op int` / `float op float` -> `float`
  - Pembagian `/` selalu menghasilkan `float`
  - `int <- int` : `PASS`
  - `float <- float` : `PASS`
  - `float <- int` : `PASS` (konversi numerik implisit `int` ke `float`)
  - `int <- float` : `FAIL` (`float` tidak boleh masuk ke `int` tanpa konversi eksplisit)
  - Variabel belum dideklarasikan pada assignment/ekspresi/`expect` : `FAIL` (`SCOPE`)
  - Deklarasi ulang nama variabel yang sudah ada : `FAIL` (`REDECLARATION`)
  - Operasi `str + float` atau pemanggilan/return fungsi Python bertipe non-numerik untuk target numerik : `FAIL`

### e. Report Generator (`dsl_code_analyzer/reports/result.py`)
- Menghasilkan objek `EvaluationReport` berisi daftar `Finding` dengan nomor baris, jenis pemeriksaan, status (`PASS`, `FAIL`, `ERROR`), pesan penjelasan, serta tipe yang diharapkan dan ditemukan (`Expected` / `Found`).
- `format_report()` menampilkan daftar temuan, ringkasan jumlah `PASS`, `FAIL`, `ERROR`, status akhir, dan `Symbol Table DSL`.

---

## 8. Implementasi Awal Teman (`tipe.py` dan `uji.dsl`)

Berkas `Pertemuan-12/tipe.py` dan `Pertemuan-12/uji.dsl` tetap dipertahankan utuh sebagai referensi awal. Implementasi awal tersebut sudah berhasil memakai Lark LALR untuk mengecek deklarasi/assignment `int` dan `float` pada `uji.dsl`, namun memiliki keterbatasan:
1. Grammar masih ditulis langsung di dalam string Python, belum terpisah di file `.lark` dan belum didokumentasikan dalam EBNF.
2. Parsing, transformasi tree, rule checking, dan pencetakan hasil tercampur di satu script/kelas `TypeChecker`.
3. Belum ada penanganan syntax error Lark (`UnexpectedInput`), belum ada laporan terstruktur `PASS`/`FAIL`/`ERROR`, serta belum mendukung unary operator, `expect`, maupun integrasi informasi CST Python dari Tree-sitter.

---

## 9. Contoh Input dan Output

### Contoh Input DSL (`dsl_code_analyzer/rules/assignment.dsl`)
```text
int jumlah_item = 3;
float harga_satuan = 15000.5;
float total_sementara = jumlah_item * harga_satuan;
float rata_rata = jumlah_item / 2;

expect total_sementara : float;
expect rata_rata : float;

check python all;
```

### Contoh Output Parse Tree DSL (`pretty()`) dan Laporan Ringkas (`--errors-only`)
```text
=== [JALUR B] PARSE TREE DSL (LARK LALR pretty()) ===
start
  declaration
    int
    jumlah_item
    int_lit	3
  declaration
    float
    harga_satuan
    float_lit	15000.5
  declaration
    float
    total_sementara
    mul
      var	jumlah_item
      var	harga_satuan
  declaration
    float
    rata_rata
    div
      var	jumlah_item
      int_lit	2
  expect_stmt
    total_sementara
    float
  expect_stmt
    rata_rata
    float
  check_python_stmt
    py_target	all
```

Laporan saat dijalankan pada `simple_order_management.py`:
- `Status Akhir: FAIL`
- `Ringkasan: PASS=34, FAIL=3, ERROR=0, Total=37`
- Tiga temuan `FAIL` pada `simple_order_management.py`:
  1. Baris 53 (`PYTHON_CALL`): `order.calculate_tax("0.11")` mengharapkan `float`, menerima `str`.
  2. Baris 89 (`PYTHON_OPERATION`): `"Total: " + total` tidak kompatibel (`str + float`).
  3. Baris 89 (`PYTHON_RETURN`): `calculate_bulk_price()` mengharapkan `float`, menerima `error` dari operasi `str + float`.

---

## 10. Ringkasan Hasil Pengujian (`run_tests.py`)

Seluruh 9 skenario pada `dsl_code_analyzer/run_tests.py` berhasil dijalankan dan diverifikasi:

| No | Skenario Pengujian | File Input | Status Akhir | Ringkasan (`PASS / FAIL / ERROR`) |
| --- | --- | --- | --- | --- |
| 1 | Skenario valid `int`/`float`, `+`, `*`, `/`, unary, `int -> float` | `test_01_valid_numeric.dsl` | `PASS` | `PASS=19, FAIL=0, ERROR=0` |
| 2 | Assignment `float` ke `int` (literal, ekspresi, assignment, `/`) | `test_02_float_to_int.dsl` | `FAIL` | `PASS=2, FAIL=4, ERROR=0` |
| 3 | Variabel belum dideklarasikan (assignment, RHS, `expect`) | `test_03_undeclared_var.dsl` | `FAIL` | `PASS=1, FAIL=4, ERROR=0` |
| 4 | Operasi tipe tidak sesuai + `check python operations` | `test_04_type_mismatch_ops.dsl` + `simple_order_management.py` | `FAIL` | `PASS=10, FAIL=4, ERROR=0` |
| 5 | Kesalahan sintaks DSL | `test_05_syntax_error.dsl` | `ERROR` | `PASS=0, FAIL=0, ERROR=1` |
| 6 | Kompatibilitas file awal teman | `../uji.dsl` | `FAIL` | `PASS=3, FAIL=2, ERROR=0` |
| 7 | Integrasi end-to-end Manajemen Order | `assignment.dsl` + `simple_order_management.py` | `FAIL` | `PASS=34, FAIL=3, ERROR=0` |
| 8 | Integrasi end-to-end kode contoh mahasiswa | `python_numeric_check.dsl` + `student_code.py` | `FAIL` | `PASS=14, FAIL=2, ERROR=0` |
| 9 | `check python all` tanpa `program_info` | `python_numeric_check.dsl` (`source=None`) | `ERROR` | `ERROR=1` (`PIPELINE`) |
