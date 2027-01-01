"""Public example, two ordinary checks, four boundaries, then independent probes.

Cases call each extracted function or the small adapter in ADAPT. These run in WASI only.
"""

from .sources import CASES

# All examples are immutable input literals. Adapters construct fresh objects for each call.
ADAPT = {
    "column": "def f(cell, allow=False): return cell_name_to_rowx_colx(cell,allow_no_col=allow)",
    "argument": """def f(var, required=False, nargs=1, deprecated=False, metavar=None):
    ctx=NS(type=NS(get_metavar=lambda **kw:var),name='size',required=required,nargs=nargs,
           deprecated=deprecated,metavar=metavar)
    return make_metavar(ctx,None)""",
    "hour": """def f(time):
    ctx=NS(_TIME_SEP=b':',_FRACTION_REGEX=re.compile(rb'[.,]([0-9]+)'),_parse_tzstr=lambda x:x)
    return _parse_isotime(ctx,time)""",
    "stamp": """class Stamp:
    def __init__(self,key):
        self.key=key
    def __call__(self,logger,name,event):
        event[self.key]='now'
        return event
def f(key,fields):
    return __call__(NS(stamper=Stamp(key)),None,'info',dict(fields))""",
    "url": """class ValidationError(Exception): pass
def f(value,signed=True,lower=None,upper=None):
    return to_url(NS(signed=signed,min=lower,max=upper),value)""",
    "length": """def f(a,b):
    ctx=NS(maximum=lambda x,y:max(len(x),len(y)),distance=lambda x,y:abs(len(x)-len(y)))
    return normalized_distance(ctx,a,b)""",
    "duration": """class relativedelta:
    years=months=days=hours=minutes=seconds=leapdays=0
    weekday=year=month=day=hour=minute=second=microsecond=None
    def __init__(self,microseconds,absolute=None,seconds=0):
        self.microseconds=microseconds
        self.microsecond=absolute
        self.seconds=seconds
def f(a,b,x=None,y=None,s=0,t=0):
    return __eq__(relativedelta(a,x,s),relativedelta(b,y,t))""",
    "level": "def f(method,fields=None): return add_log_level(None,method,dict(fields or {}))",
    "entity": "def f(text): return code_unescape(None,text)",
    "config": """def fail(*args): raise ValueError()
def f(line): return _parseline(NS(_raise=fail),line,1)""",
    "fraction": """def f(us,width):
    obj=NS(value=NS(microsecond=us),format=lambda v,n:'%0*d' % (n,v))
    return format_frac_seconds(obj,width)""",
    "name": """class Pretend:
    @property
    def __class__(self): return str
class Other(Pretend): pass
def f(obj):
    if obj=='pretend': obj=Pretend()
    elif obj=='child': obj=Other()
    elif obj=='ellipsis': obj=Ellipsis
    return object_type_repr(obj)""",
    "option": """def fail(*args): raise ValueError()
def f(value): return convert(NS(fail=fail),value,None,None)""",
    "logging": """def f(fields):
    v=render_to_log_kwargs(None,'info',dict(fields))
    return sorted((k,sorted(val.items()) if k=='extra' else val) for k,val in v.items())""",
}
PRE = {
    "boolean": "string_type=str",
    "column": """X12_MAX_COLS=16384
_UPPERCASE_1_REL_INDEX={c:i+1 for i,c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}
_UPPERCASE_1_REL_INDEX.update(dict.fromkeys('123456789',0))""",
}


def singles(seq):
    return [(v,) for v in seq]


def item(note, *values):
    return (note, list(values))


DATA = {
    "plural": item(
        "Fractional counts greater than one need the plural. Preserve the printed count and explicit plural forms.",
        (1.5, "hour"),
        (1, "day"),
        (3, "item"),
        ("1.0", "bird"),
        (0, "bird"),
        (-1, "year"),
        (2, "person", "people"),
        *[(n, "mouse", "mice") for n in (1.01, 1.999, "1.2", 1.3, 1.0, "1", -2, 10, 0.5, "0.1")],
    ),
    "tag": item(
        "The macOS compatibility tag is fat3, not fat32. Keep architecture and OS version constraints and tag order.",
        ((13, 1), "x86_64"),
        ((11, 0), "arm64"),
        ((10, 4), "ppc64"),
        ((10, 3), "i386"),
        ((10, 7), "ppc"),
        ((10, 6), "ppc64"),
        ((13, 0), "intel"),
        *[
            (v, a)
            for v in ((10, 2), (10, 5), (10, 6), (11, 1))
            for a in ("x86_64", "i386", "ppc", "arm64", "riscv")
        ],
    ),
    "hour": item(
        "Reject inconsistent separators in ISO clock times. Complete compact or colon-separated forms, optional fractions and time zone suffixes still work.",
        *singles(
            [
                b"01:0212",
                b"12:01:05",
                b"123456",
                b"12:34",
                b"24:00:00",
                b"01:21Z",
                b"00:12:13.456",
                b"14:3015",
                b"01:2000",
                b"00:0000",
                b"12:1001Z",
                b"1234",
                b"01",
                b"00:12:01,2",
                b"23:59:59+00:00",
                b"24:00",
                b"24:00:01",
                b"01:02:",
                b"13:04:01.000007",
                b"07:3459.0",
            ]
        ),
    ),
    "integer": item(
        "Overflow while converting scientific notation in a string should return the configured default. Preserve base handling and existing conversions.",
        ("1e400", -1),
        ("42",),
        ("ff", 0, 16),
        ("1.25",),
        ("bad", 7),
        (None, 8),
        (-2.5,),
        *[
            (s, 23)
            for s in (
                "1e99999",
                "-1e330",
                "inf",
                "-inf",
                "nan",
                "2.3",
                "1e2",
                False,
                "+03",
                "",
                3.4,
            )
        ],
    ),
    "argument": item(
        "Optional arguments with a metavar already enclosed in square brackets get doubled brackets. Keep all other synopsis rules.",
        ("[A|B]",),
        ("A",),
        ("X", True),
        ("",),
        ("a", False, 2),
        ("X", False, 1, False, "CUSTOM"),
        ("x", False, 1, True),
        *[
            (s, required, 2)
            for s in ("[a|b]", "[DATE]", "x[1]", "[first", "last]", "[]", None)
            for required in (False, True)
        ],
        ("[a]", False, 1, True),
    ),
    "digits": item(
        "Formatting small negative decimals drops the zero before the decimal point. Strip padding only in scientific exponents. Keep the shorter representation rule.",
        *singles(
            [
                -0.12349,
                123,
                1.2,
                0,
                1e7,
                1.23e-6,
                12345,
                -0.1234,
                -0.1,
                -0.10101,
                -0.00045678,
                -0.99876,
                0.00001234,
                123456789,
                0.01,
                -1.2345e-5,
                0.0003,
                -10,
            ]
        ),
    ),
    "stamp": item(
        "The timestamp key is configurable as self.stamper.key. Preserve an existing entry under the selected key and stamp when it is absent.",
        ("ts", {"ts": "old"}),
        ("timestamp", {}),
        ("timestamp", {"timestamp": "before"}),
        ("stamp", {}),
        ("x", {"n": 3}),
        ("timestamp", {"timestamp": None}),
        ("when", {"n": 0}),
        *[
            (key, fields)
            for key in ("at", "tick")
            for fields in (
                {key: 0},
                {key: None},
                {key: ""},
                {"timestamp": 1},
                {"timestamp": 1, key: "then"},
                {"z": 1},
            )
        ],
    ),
    "variant": item(
        "Normalize locale variants to upper case for file lookup. Keep existing language, script and territory conventions.",
        *singles(["en_us_posix", "en", "es_ES", "zh_Hant_TW", "en_150", "pt_BR.UTF-8", "xx_419"]),
        *singles(
            [
                "ca_es_valencia",
                "CA_ES_Valencia",
                "de_de_1901",
                "sl_rozaj",
                "en_us_Posix",
                "fr_CA_TESTS@euro",
                "en_us_AbCDE",
                "en__US",
                "de_AT",
                "zh_hans_cn_foobar",
            ]
        ),
        ("ca-ES-valencia", "-"),
    ),
    "boolean": item(
        "The string 'none' should give False by default, or None with preserve_none enabled. Match it case-insensitively.",
        ("None",),
        ("yes",),
        ("false",),
        (None,),
        ("none", True, True),
        ("", False),
        ("error",),
        *[
            (x, fail, keep)
            for x in ("NONE", "none", "None", "0", "off", None, 0, 1)
            for fail, keep in ((False, True), (False, False))
        ],
        ("NoNe", True, False),
    ),
    "url": item(
        "Tiny signed negative floats must expand to ordinary decimal text with the minus sign before zero. Preserve range checks and other formats.",
        (-1.3e-7,),
        (0.5,),
        (1e-8,),
        (-1, False),
        (-0.0,),
        (4.0, True, None, 3),
        (1e18,),
        *singles(
            [
                -1e-6,
                -2.56e-11,
                -9e-15,
                -1e-9,
                1.2e-7,
                -9999.5,
                0.0,
                2.7e25,
                -5e17,
                "-4.5e-7",
                "inf",
                "nan",
            ]
        ),
        (-1e-6, False),
    ),
    "year": item(
        "Validate ISO week and day before converting. Week is 1 through 53 and weekday 1 through 7, otherwise raise ValueError.",
        (2020, 54, 3),
        (2022, 3, 4),
        (2024, 11, 5),
        (2020, 53, 7),
        (2019, 0, 3),
        (2018, 1, 0),
        (2021, 1, 1),
        *[(2023, w, d) for w in (-2, 1, 53, 54) for d in (-1, 1, 7, 8)],
    ),
    "length": item(
        "Normalized distance between empty sequences must be zero. Preserve division for nonempty inputs.",
        ("", ""),
        ("a", "bb"),
        ("aa", "ba"),
        ("aa", ""),
        ("", "bb"),
        ("abc", "abc"),
        ([1], [1, 2]),
        *[(a, b) for a in ([], (), b"") for b in (a, "abc", [1, 2])],
        ("long", "a"),
    ),
    "summary": item(
        "Short help must stop at the first paragraph break (two consecutive newlines), even without a period. Preserve wrapping within that paragraph and the length limit.",
        *singles(
            [
                "Alpha\n\nBeta",
                "Hello there. Extra",
                "One line",
                "One\nline",
                "",
                "First. \n\nSecond.",
                "word " * 15,
            ]
        ),
        *singles(
            [
                "Summary line without period\n\nHere is a sentence.",
                "Go now\n\nTry",
                "First\nparagraph\n\nNext",
                "\n\nOther",
                "One\n\nTwo\n\nThree",
                "Read\nme",
                "End.\n\nMore",
            ]
        ),
        ("Walk home\n\nand eat", 10),
        ("Longer phrase\n\nmore", 5),
        ("text", 4),
    ),
    "duration": item(
        "Equality ignores differences in the relative microseconds field (microseconds). Preserve absolute microsecond and all existing comparisons.",
        (10, 11),
        (1, 1),
        (0, 0, 3, 4),
        (2, 2, None, None, 2, 3),
        (-1, -1),
        (0, 0),
        (1, 1, 4, 4),
        *[(x, y, 9, 9) for x in (-2, 0, 1, 900) for y in (-2, 1, 5)],
        (0, 0, 1, 2, 3, 4),
    ),
    "column": item(
        "Excel column letters may be lower case or mixed case. The lookup holds uppercase letters. Keep one-based input and zero-based row and column results.",
        ("ab13",),
        ("A3",),
        ("ZZ1",),
        ("XFD1",),
        ("9",),
        ("73", True),
        ("Z0",),
        *singles(
            [
                "a1",
                "z99",
                "Aa1",
                "aA33",
                "aa4",
                "bB3",
                "xfD19",
                "XfD300",
                "XFE1",
                "A1",
                "BC13",
                "!5",
                "1",
                "2A",
            ]
        ),
    ),
    "level": item(
        "Exception logging uses the error level. Preserve other names and the warn alias.",
        ("exception",),
        ("warn",),
        ("debug",),
        ("warning",),
        ("error",),
        ("info", {"level": "old"}),
        ("other", {}),
        *[
            (m, {"flag": 3, "level": "before"})
            for m in (
                "exception",
                "error",
                "warn",
                "warning",
                "info",
                "debug",
                "EXCEPTION",
                "critical",
            )
        ],
        ("exception", {"event": "boom"}),
    ),
    "entity": item(
        "Decode angle brackets and ampersands exactly once. An escaped ampersand may introduce another entity that should remain literal.",
        *singles(
            [
                "&amp;lt;",
                "&lt;",
                "&amp;",
                "&gt;",
                "&amp;amp;",
                "",
                "foo & bar",
                "&amp;gt;",
                "&amp;lt;one&amp;gt;",
                "&lt;x&gt; &amp;gt;",
                "&amp;amp;lt;",
                "&quot;",
                "none",
                "&lt; &gt; &amp;",
                "&&amp;lt;",
                "&amp;lt;&amp;gt;",
                "&amp;quot;",
            ]
        ),
    ),
    "grouping": item(
        "Negative numbers sometimes acquire a comma next to the minus sign. Group just the digits. Keep the existing decimal truncation.",
        (-123456,),
        (12345,),
        (-12,),
        (0,),
        (-1.5,),
        (-1234.99, 1),
        (1.9, 0),
        *singles(
            [-123, -100, -100000, -123456789, -123456.345, -99.9, 1000, 1.0, -0.0, "-987654.1"]
        ),
        (-123.898, 2),
        (-789.0, 0),
    ),
    "timestamp": item(
        "Boolean inputs must not be accepted as timestamps, even though float() accepts them. Keep ordinary integers and numeric strings.",
        *singles(
            [
                True,
                100,
                "1.5",
                0,
                "",
                None,
                1,
                False,
                "0",
                0.0,
                1.0,
                -1,
                "yes",
                "bad",
                [],
                {},
                "1",
                10.2,
            ]
        ),
    ),
    "config": item(
        "Choose whichever of '=' or ': ' appears first as the delimiter. Preserve later delimiters in the value, as well as comments, continuation and section rules.",
        *singles(
            [
                "key=alpha: beta",
                "x=1",
                "x: 1",
                "[a]",
                "  more",
                "=value",
                "x: y=z",
                "a = x: y",
                "a:b=val: extra",
                "a=b=c: d",
                "a: : = ",
                "a:=1: two",
                "a: b = c",
                "no delimiter",
                " #value",
                "[key=val]",
                "  y=7: x",
                "key == value # text",
                "a: b: c",
            ]
        ),
    ),
    "fraction": item(
        "Truncate fractional seconds to num digits without rounding or carrying. For more than six digits, pad with trailing zeros.",
        (987654, 2),
        (123000, 3),
        (0, 1),
        (1, 6),
        (0, 7),
        (500000, 1),
        (120000, 2),
        *[(us, n) for us in (799, 34567, 990000, 999500, 999999) for n in (1, 2, 4, 5, 6, 8)],
    ),
    "name": item(
        "Use the actual runtime type when an instance overrides __class__. Preserve special objects, builtins and module qualification.",
        *singles(
            [
                "pretend",
                1,
                "text",
                None,
                "ellipsis",
                [],
                {},
                "child",
                3.2,
                False,
                (),
                42,
                "ordinary",
                b"hello",
                {"v": 1},
            ]
        ),
    ),
    "option": item(
        "Boolean option strings may have surrounding whitespace. Preserve invalid-input errors and actual bool inputs.",
        *singles(
            [
                " true ",
                "yes",
                "n",
                True,
                False,
                "OFF",
                "wrong",
                " on",
                "no  ",
                " 1 ",
                "0\t",
                " t\n",
                " F ",
                " Yes ",
                "\rfalse ",
                " y ",
                "a b",
                "",
                "   ",
                " o n ",
                "off",
            ]
        ),
    ),
    "logging": item(
        "Pass lowercase stacklevel as a logging keyword, like exc_info. Camel-case stackLevel belongs with extra fields.",
        *singles(
            [
                {"event": "ok", "stacklevel": 2},
                {"event": "hi"},
                {"event": "a", "x": 3},
                {"event": "b", "exc_info": False},
                {"event": "c", "stack_info": 1},
                {"event": "d", "misc": None},
                {"event": "z", "stack_info": False, "exc_info": None},
                *[
                    {"event": "run", "n": 3, k: v, "exc_info": True}
                    for k in ("stackLevel", "stacklevel", "stack_info")
                    for v in (1, 0, None)
                ],
                {"event": "x", "stacklevel": 1, "stackLevel": 2},
            ]
        ),
    ),
}


def calls(key):
    return ["f(" + ", ".join(map(repr, args)) + ")" for args in DATA[key][1]]


def adapter(key):
    symbol = CASES[key][3].split(".")[-1]
    return ADAPT.get(key, "f=" + symbol)
