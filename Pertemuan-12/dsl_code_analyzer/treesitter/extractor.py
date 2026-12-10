"""Ekstraksi informasi semantik numerik (int dan float) dari CST Tree-sitter (Jalur A)."""

from dataclasses import dataclass, field
from typing import Iterable

from tree_sitter import Node

from .parser import PythonParseResult, PythonSyntaxIssue


NUMERIC_TYPES = {"int", "float"}
ARITHMETIC_OPS = {"+", "-", "*", "/", "//", "%", "**"}
AUGMENTED_OP_MAP = {"+=": "+", "-=": "-", "*=": "*", "/=": "/", "//=": "//", "%=": "%", "**=": "**"}


@dataclass
class MethodSignature:
    """Tanda tangan fungsi atau method beserta parameter bertipe dan tipe kembali."""

    name: str
    params: dict[str, str] = field(default_factory=dict)
    return_type: str | None = None


@dataclass
class ClassInfo:
    """Informasi class Python yang diekstrak dari CST."""

    name: str
    attributes: dict[str, str] = field(default_factory=dict)
    methods: dict[str, MethodSignature] = field(default_factory=dict)
    list_elements: dict[str, str] = field(default_factory=dict)


@dataclass
class NumericAssignment:
    """Informasi assignment variabel/atribut terkait tipe numerik di Python."""

    line: int
    scope_name: str
    target_name: str
    annotated_type: str | None
    inferred_type: str | None
    previous_type: str | None
    expression_text: str
    is_augmented: bool = False


@dataclass
class NumericOperation:
    """Informasi operasi aritmetika pada CST Python."""

    line: int
    scope_name: str
    operator: str
    left_type: str | None
    right_type: str | None
    result_type: str | None
    expression_text: str


@dataclass
class NumericCallArg:
    """Informasi argumen pemanggilan fungsi/method dengan parameter bertipe numerik."""

    line: int
    caller_scope: str
    callee_name: str
    param_name: str
    expected_type: str
    actual_type: str | None
    arg_text: str


@dataclass
class NumericReturn:
    """Informasi pernyataan return pada fungsi dengan anotasi tipe numerik."""

    line: int
    function_name: str
    expected_return: str
    actual_return: str | None
    return_text: str


@dataclass
class ProgramInfo:
    """Hasil ekstraksi CST Python yang diteruskan ke evaluator pipeline."""

    source_file: str
    cst_root_type: str
    syntax_issues: list[PythonSyntaxIssue] = field(default_factory=list)
    classes: dict[str, ClassInfo] = field(default_factory=dict)
    functions: dict[str, MethodSignature] = field(default_factory=dict)
    numeric_assignments: list[NumericAssignment] = field(default_factory=list)
    numeric_operations: list[NumericOperation] = field(default_factory=list)
    numeric_calls: list[NumericCallArg] = field(default_factory=list)
    numeric_returns: list[NumericReturn] = field(default_factory=list)


def _node_text(node: Node | None, source_bytes: bytes) -> str:
    if node is None:
        return ""
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _line(node: Node) -> int:
    return node.start_point.row + 1


def _walk_all(node: Node) -> Iterable[Node]:
    yield node
    for child in node.named_children:
        yield from _walk_all(child)


def _extract_params_and_return(func_node: Node, source_bytes: bytes) -> MethodSignature:
    name = _node_text(func_node.child_by_field_name("name"), source_bytes)
    params_node = func_node.child_by_field_name("parameters")
    return_node = func_node.child_by_field_name("return_type")

    params: dict[str, str] = {}
    if params_node is not None:
        for param in params_node.named_children:
            if param.type == "typed_parameter" and param.named_children:
                p_name = _node_text(param.named_children[0], source_bytes)
                ann = param.child_by_field_name("type")
                if ann is not None:
                    params[p_name] = _node_text(ann, source_bytes)
            elif param.type == "typed_default_parameter":
                p_name_node = param.child_by_field_name("name")
                ann = param.child_by_field_name("type")
                if p_name_node is not None and ann is not None:
                    params[_node_text(p_name_node, source_bytes)] = _node_text(ann, source_bytes)

    return_type = _node_text(return_node, source_bytes) if return_node is not None else None
    return MethodSignature(name=name, params=params, return_type=return_type)


def _resolve_binary_result(op: str, left_type: str | None, right_type: str | None) -> str | None:
    if left_type is None or right_type is None:
        return None
    if left_type == "error" or right_type == "error":
        return "error"

    if op == "+" and "str" in (left_type, right_type):
        if left_type == "str" and right_type == "str":
            return "str"
        return "error"

    if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
        if op == "/":
            return "float"
        return "float" if "float" in (left_type, right_type) else "int"

    return "error"


def _infer_expr_type(
    node: Node | None,
    source_bytes: bytes,
    env: dict[str, str],
    classes: dict[str, ClassInfo],
    functions: dict[str, MethodSignature],
    owner_class: str | None,
) -> str | None:
    if node is None:
        return None

    kind = node.type
    if kind == "integer":
        return "int"
    if kind == "float":
        return "float"
    if kind == "string":
        return "str"
    if kind in ("true", "false"):
        return "bool"
    if kind == "none":
        return "None"
    if kind == "identifier":
        return env.get(_node_text(node, source_bytes))
    if kind == "parenthesized_expression" and node.named_children:
        return _infer_expr_type(node.named_children[0], source_bytes, env, classes, functions, owner_class)

    if kind == "unary_operator":
        arg_type = _infer_expr_type(
            node.child_by_field_name("argument"), source_bytes, env, classes, functions, owner_class
        )
        return arg_type if arg_type in NUMERIC_TYPES else None

    if kind == "attribute":
        obj_node = node.child_by_field_name("object")
        attr_node = node.child_by_field_name("attribute")
        if obj_node is None or attr_node is None:
            return None
        attr_name = _node_text(attr_node, source_bytes)
        if obj_node.type == "identifier":
            obj_name = _node_text(obj_node, source_bytes)
            target_class = owner_class if obj_name == "self" else env.get(obj_name)
            if target_class and target_class in classes:
                return classes[target_class].attributes.get(attr_name)
        return None

    if kind == "call":
        fn_node = node.child_by_field_name("function")
        if fn_node is None:
            return None
        if fn_node.type == "identifier":
            fn_name = _node_text(fn_node, source_bytes)
            if fn_name in classes:
                return fn_name
            if fn_name in functions:
                return functions[fn_name].return_type
            if fn_name in ("int", "float", "str", "bool"):
                return fn_name
        elif fn_node.type == "attribute":
            obj_node = fn_node.child_by_field_name("object")
            method_node = fn_node.child_by_field_name("attribute")
            if obj_node is not None and method_node is not None and obj_node.type == "identifier":
                obj_name = _node_text(obj_node, source_bytes)
                target_class = owner_class if obj_name == "self" else env.get(obj_name)
                method_name = _node_text(method_node, source_bytes)
                if target_class and target_class in classes:
                    sig = classes[target_class].methods.get(method_name)
                    if sig is not None:
                        return sig.return_type
        return None

    if kind == "binary_operator":
        op = next((c.type for c in node.children if c.type in ARITHMETIC_OPS), None)
        if op is None:
            return None
        left_type = _infer_expr_type(
            node.child_by_field_name("left"), source_bytes, env, classes, functions, owner_class
        )
        right_type = _infer_expr_type(
            node.child_by_field_name("right"), source_bytes, env, classes, functions, owner_class
        )
        return _resolve_binary_result(op, left_type, right_type)

    return None


def _collect_classes_and_functions(
    root: Node, source_bytes: bytes
) -> tuple[dict[str, ClassInfo], dict[str, MethodSignature], dict[int, str]]:
    classes: dict[str, ClassInfo] = {}
    functions: dict[str, MethodSignature] = {}
    class_ranges: list[tuple[int, int, str]] = []
    class_nodes: dict[str, Node] = {}

    for node in root.named_children:
        if node.type == "class_definition":
            cls_name = _node_text(node.child_by_field_name("name"), source_bytes)
            cls_info = ClassInfo(name=cls_name)
            body = node.child_by_field_name("body")
            if body is not None:
                for child in body.named_children:
                    if child.type == "function_definition":
                        sig = _extract_params_and_return(child, source_bytes)
                        cls_info.methods[sig.name] = sig
            classes[cls_name] = cls_info
            class_nodes[cls_name] = node
            class_ranges.append((node.start_byte, node.end_byte, cls_name))
        elif node.type == "function_definition":
            sig = _extract_params_and_return(node, source_bytes)
            functions[sig.name] = sig

    # Inferensi tipe awal atribut self.* (terutama pada __init__) dan elemen list
    for cls_name, cls_node in class_nodes.items():
        cls_info = classes[cls_name]
        init_sig = cls_info.methods.get("__init__")
        init_env = dict(init_sig.params) if init_sig else {}

        for node in _walk_all(cls_node):
            if node.type == "assignment":
                left = node.child_by_field_name("left")
                right = node.child_by_field_name("right")
                if left is not None and left.type == "attribute":
                    obj = left.child_by_field_name("object")
                    attr = left.child_by_field_name("attribute")
                    if obj is not None and attr is not None and _node_text(obj, source_bytes) == "self":
                        inferred = _infer_expr_type(right, source_bytes, init_env, classes, functions, cls_name)
                        if inferred:
                            cls_info.attributes[_node_text(attr, source_bytes)] = inferred

    func_owner: dict[int, str] = {}
    for func in _walk_all(root):
        if func.type != "function_definition":
            continue
        for start_b, end_b, cls_name in class_ranges:
            if func.start_byte > start_b and func.end_byte <= end_b:
                func_owner[func.start_byte] = cls_name
                break

    return classes, functions, func_owner


@dataclass
class _ScopeContext:
    """Konteks internal saat menelusuri satu scope Python."""

    scope_name: str
    owner_class: str | None
    expected_return: str | None
    source_bytes: bytes
    classes: dict[str, ClassInfo]
    functions: dict[str, MethodSignature]
    program_info: ProgramInfo
    env: dict[str, str]
    recorded_ops: set[tuple[int, int]] = field(default_factory=set)

    def infer(self, node: Node | None) -> str | None:
        return _infer_expr_type(
            node, self.source_bytes, self.env, self.classes, self.functions, self.owner_class
        )


def _update_target_binding(
    target_store: dict[str, str],
    key: str,
    target_label: str,
    node: Node,
    ann_type: str | None,
    inferred: str | None,
    ctx: _ScopeContext,
) -> None:
    prev_type = target_store.get(key)
    if ann_type in NUMERIC_TYPES or inferred in NUMERIC_TYPES or prev_type in NUMERIC_TYPES:
        ctx.program_info.numeric_assignments.append(
            NumericAssignment(
                line=_line(node),
                scope_name=ctx.scope_name,
                target_name=target_label,
                annotated_type=ann_type,
                inferred_type=inferred,
                previous_type=prev_type,
                expression_text=_node_text(node, ctx.source_bytes),
                is_augmented=False,
            )
        )
    if ann_type:
        target_store[key] = ann_type
    elif inferred and inferred != "error":
        target_store[key] = inferred


def _handle_assignment(node: Node, ctx: _ScopeContext, visit_fn) -> None:
    left = node.child_by_field_name("left")
    right = node.child_by_field_name("right")
    if right is not None:
        visit_fn(right)

    ann_node = node.child_by_field_name("type")
    ann_type = _node_text(ann_node, ctx.source_bytes) if ann_node is not None else None
    inferred = ctx.infer(right)

    if left is not None and left.type == "identifier":
        target = _node_text(left, ctx.source_bytes)
        _update_target_binding(ctx.env, target, target, node, ann_type, inferred, ctx)
        return

    if left is not None and left.type == "attribute":
        obj = left.child_by_field_name("object")
        attr = left.child_by_field_name("attribute")
        if (
            obj is not None
            and attr is not None
            and _node_text(obj, ctx.source_bytes) == "self"
            and ctx.owner_class
        ):
            attr_name = _node_text(attr, ctx.source_bytes)
            _update_target_binding(
                ctx.classes[ctx.owner_class].attributes,
                attr_name,
                f"self.{attr_name}",
                node,
                ann_type,
                inferred,
                ctx,
            )


def _handle_augmented_assignment(node: Node, ctx: _ScopeContext, visit_fn) -> None:
    left = node.child_by_field_name("left")
    right = node.child_by_field_name("right")
    if right is not None:
        visit_fn(right)

    aug_tok = next((c.type for c in node.children if c.type in AUGMENTED_OP_MAP), None)
    op = AUGMENTED_OP_MAP.get(aug_tok or "", "+")
    left_t = ctx.infer(left)
    right_t = ctx.infer(right)
    result_t = _resolve_binary_result(op, left_t, right_t)
    target_name = _node_text(left, ctx.source_bytes)

    if left_t in NUMERIC_TYPES or right_t in NUMERIC_TYPES:
        ctx.program_info.numeric_assignments.append(
            NumericAssignment(
                line=_line(node),
                scope_name=ctx.scope_name,
                target_name=target_name,
                annotated_type=None,
                inferred_type=result_t,
                previous_type=left_t,
                expression_text=_node_text(node, ctx.source_bytes),
                is_augmented=True,
            )
        )
    if left is not None and left.type == "identifier" and result_t and result_t != "error":
        ctx.env[target_name] = result_t


def _handle_binary_operator(node: Node, ctx: _ScopeContext) -> None:
    op = next((c.type for c in node.children if c.type in ARITHMETIC_OPS), None)
    span = (node.start_byte, node.end_byte)
    if op is None or span in ctx.recorded_ops:
        return
    ctx.recorded_ops.add(span)

    left_t = ctx.infer(node.child_by_field_name("left"))
    right_t = ctx.infer(node.child_by_field_name("right"))
    if (left_t in NUMERIC_TYPES or right_t in NUMERIC_TYPES) or (
        left_t == "error" or right_t == "error"
    ):
        ctx.program_info.numeric_operations.append(
            NumericOperation(
                line=_line(node),
                scope_name=ctx.scope_name,
                operator=op,
                left_type=left_t,
                right_type=right_t,
                result_type=_resolve_binary_result(op, left_t, right_t),
                expression_text=_node_text(node, ctx.source_bytes),
            )
        )


def _handle_call(node: Node, ctx: _ScopeContext) -> None:
    fn_node = node.child_by_field_name("function")
    args_node = node.child_by_field_name("arguments")
    if fn_node is None or args_node is None:
        return

    sig: MethodSignature | None = None
    callee_label = _node_text(fn_node, ctx.source_bytes)

    if fn_node.type == "identifier":
        if callee_label in ctx.classes:
            sig = ctx.classes[callee_label].methods.get("__init__")
        elif callee_label in ctx.functions:
            sig = ctx.functions[callee_label]
    elif fn_node.type == "attribute":
        obj = fn_node.child_by_field_name("object")
        method = fn_node.child_by_field_name("attribute")
        if obj is not None and method is not None and obj.type == "identifier":
            obj_name = _node_text(obj, ctx.source_bytes)
            cls_name = ctx.owner_class if obj_name == "self" else ctx.env.get(obj_name)
            if cls_name and cls_name in ctx.classes:
                method_name = _node_text(method, ctx.source_bytes)
                sig = ctx.classes[cls_name].methods.get(method_name)
                callee_label = f"{cls_name}.{method_name}"

    if sig is None:
        return

    param_items = list(sig.params.items())
    for idx, arg_node in enumerate(args_node.named_children):
        if idx >= len(param_items):
            break
        p_name, p_type = param_items[idx]
        if p_type not in NUMERIC_TYPES:
            continue
        ctx.program_info.numeric_calls.append(
            NumericCallArg(
                line=_line(arg_node),
                caller_scope=ctx.scope_name,
                callee_name=callee_label,
                param_name=p_name,
                expected_type=p_type,
                actual_type=ctx.infer(arg_node),
                arg_text=_node_text(arg_node, ctx.source_bytes),
            )
        )


def _handle_return(node: Node, ctx: _ScopeContext) -> None:
    if ctx.expected_return not in NUMERIC_TYPES or not node.named_children:
        return
    actual_ret = ctx.infer(node.named_children[0])
    ctx.program_info.numeric_returns.append(
        NumericReturn(
            line=_line(node),
            function_name=ctx.scope_name,
            expected_return=ctx.expected_return,
            actual_return=actual_ret,
            return_text=_node_text(node, ctx.source_bytes),
        )
    )


def _analyze_scope(
    scope_node: Node,
    scope_name: str,
    owner_class: str | None,
    initial_env: dict[str, str],
    expected_return: str | None,
    source_bytes: bytes,
    classes: dict[str, ClassInfo],
    functions: dict[str, MethodSignature],
    program_info: ProgramInfo,
) -> None:
    ctx = _ScopeContext(
        scope_name=scope_name,
        owner_class=owner_class,
        expected_return=expected_return,
        source_bytes=source_bytes,
        classes=classes,
        functions=functions,
        program_info=program_info,
        env=dict(initial_env),
    )

    def visit(node: Node) -> None:
        if node is not scope_node and node.type in ("function_definition", "class_definition"):
            return
        if node.type == "assignment":
            _handle_assignment(node, ctx, visit)
            return
        if node.type == "augmented_assignment":
            _handle_augmented_assignment(node, ctx, visit)
            return

        for child in node.named_children:
            visit(child)

        if node.type == "binary_operator":
            _handle_binary_operator(node, ctx)
        elif node.type == "call":
            _handle_call(node, ctx)
        elif node.type == "return_statement":
            _handle_return(node, ctx)

    visit(scope_node)


def extract_program_info(parse_result: PythonParseResult) -> ProgramInfo:
    """Mengekstrak informasi tipe numerik int/float dari CST Python menjadi ProgramInfo."""
    root = parse_result.root_node
    source_bytes = parse_result.source_bytes

    classes, functions, func_owner = _collect_classes_and_functions(root, source_bytes)

    program_info = ProgramInfo(
        source_file=str(parse_result.source_path),
        cst_root_type=root.type,
        syntax_issues=list(parse_result.syntax_issues),
        classes=classes,
        functions=functions,
    )

    # Analisis statement tingkat modul (di luar fungsi/class)
    _analyze_scope(
        scope_node=root,
        scope_name="<module>",
        owner_class=None,
        initial_env={},
        expected_return=None,
        source_bytes=source_bytes,
        classes=classes,
        functions=functions,
        program_info=program_info,
    )

    # Analisis setiap definisi fungsi dan method
    for func in _walk_all(root):
        if func.type != "function_definition":
            continue
        owner = func_owner.get(func.start_byte)
        sig = (
            classes[owner].methods.get(_node_text(func.child_by_field_name("name"), source_bytes))
            if owner
            else functions.get(_node_text(func.child_by_field_name("name"), source_bytes))
        )
        if sig is None:
            sig = _extract_params_and_return(func, source_bytes)

        scope_label = f"{owner}.{sig.name}" if owner else sig.name
        body = func.child_by_field_name("body")
        if body is not None:
            _analyze_scope(
                scope_node=body,
                scope_name=scope_label,
                owner_class=owner,
                initial_env=sig.params,
                expected_return=sig.return_type,
                source_bytes=source_bytes,
                classes=classes,
                functions=functions,
                program_info=program_info,
            )

    return program_info
