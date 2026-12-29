"""Tiny integer-expression interpreter. Model-generated code is never executed."""

import ast
import operator

REF = {
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
}
OPS = {
    ast.Gt: operator.gt,
    ast.Lt: operator.lt,
    ast.GtE: operator.ge,
    ast.LtE: operator.le,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
}


def operand(node, x, variable):
    if type(node) is ast.Name and node.id == variable:
        return x
    if type(node) is ast.Constant and type(node.value) is int and abs(node.value) <= 1000:
        return node.value
    raise ValueError("operand outside test language")


def interpret(node, x, variable):
    if type(node) is ast.Compare and len(node.ops) == 1:
        left, op, right = node.left, node.ops[0], node.comparators[0]
    elif type(node) is ast.BinOp:
        left, op, right = node.left, node.op, node.right
    else:
        raise ValueError("expected a single arithmetic operation or comparison")
    if type(op) not in OPS:
        raise ValueError("unsupported operator")
    return OPS[type(op)](operand(left, x, variable), operand(right, x, variable))


def check_line(text, op, number, variable="x"):
    if not text or len(text) > 120 or not text.isascii() or len(text.splitlines()) != 1:
        return False
    try:
        tree = ast.parse(f"def subject({variable}):\n" + text + "\n")
        if len(tree.body) != 1 or len(tree.body[0].body) != 1:
            return False
        stmt = tree.body[0].body[0]
        if type(stmt) is not ast.Return:
            return False
        for x in range(-64, 65):
            got = interpret(stmt.value, x, variable)
            expected = REF[op](x, number)
            if type(got) is not type(expected) or got != expected:
                return False
    except (SyntaxError, ValueError):
        return False
    return True
