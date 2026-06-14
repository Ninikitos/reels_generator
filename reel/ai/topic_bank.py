"""
Topic taxonomy for @nickilin.dev coding content.

Organized by category so the researcher can spread snippets evenly
across the programming landscape — nothing too repetitive, good variety
for an audience prepping for coding interviews.
"""

from __future__ import annotations

TOPIC_BANK: dict[str, list[str]] = {

    "python_gotchas": [
        "mutable default arguments",
        "late binding closures",
        "chained comparisons",
        "is vs == for integers",
        "list multiplication with mutable objects",
        "augmented assignment on lists vs tuples",
        "truthiness of empty containers",
        "walrus operator edge cases",
        "string interning",
        "integer caching (-5 to 256)",
    ],

    "python_builtins": [
        "map and filter vs list comprehensions",
        "zip and zip_longest",
        "enumerate behavior",
        "sorted vs list.sort key parameter",
        "any and all with generators",
        "sum with start value",
        "min and max with key argument",
        "reversed and range",
        "vars, dir, type introspection",
        "isinstance vs type equality",
    ],

    "data_types": [
        "list slicing tricks",
        "dict.get vs dict[]",
        "set operations: union, intersection, difference",
        "frozenset as dict key",
        "tuple unpacking and starred assignment",
        "string methods: split, join, strip, replace",
        "f-string formatting and expressions",
        "bytes vs str",
        "None comparisons",
        "boolean as subclass of int",
    ],

    "data_structures": [
        "stack using a list",
        "queue using collections.deque",
        "defaultdict behavior",
        "Counter most_common",
        "OrderedDict vs regular dict",
        "heapq push and pop",
        "bisect for sorted insertion",
        "namedtuple vs dataclass",
        "ChainMap lookup order",
        "array module vs list performance",
    ],

    "oop": [
        "dunder __str__ vs __repr__",
        "classmethod vs staticmethod",
        "property getter and setter",
        "multiple inheritance MRO",
        "__slots__ memory optimization",
        "dataclass field defaults",
        "__eq__ and __hash__ contract",
        "abstract base class enforcement",
        "__call__ making objects callable",
        "descriptor protocol __get__",
    ],

    "functional_python": [
        "lambda with map",
        "functools.reduce",
        "functools.partial application",
        "itertools.chain",
        "itertools.groupby",
        "itertools.product for combinations",
        "generator expression vs list comprehension memory",
        "yield from delegation",
        "functools.lru_cache memoization",
        "operator module functions",
    ],

    "algorithms": [
        "binary search implementation",
        "two pointer technique",
        "sliding window on a list",
        "fibonacci with memoization vs iteration",
        "merge sort divide and conquer",
        "quick select algorithm",
        "BFS with a queue",
        "DFS with a stack",
        "topological sort",
        "kadane algorithm for max subarray",
    ],

    "complexity_and_performance": [
        "list append vs insert at 0 complexity",
        "dict lookup O(1) vs list search O(n)",
        "set membership vs list membership",
        "generator lazy evaluation memory",
        "string concatenation in a loop vs join",
        "deep copy vs shallow copy performance",
        "local variable access vs global in loops",
        "list comprehension vs for loop speed",
        "numpy array vs list for math",
        "slots vs dict attribute storage",
    ],

    "concurrency": [
        "GIL and threading for CPU-bound tasks",
        "threading vs multiprocessing use cases",
        "asyncio event loop basics",
        "async def and await",
        "concurrent.futures ThreadPoolExecutor",
        "queue.Queue for thread-safe communication",
        "daemon threads behavior",
        "asyncio.gather vs asyncio.wait",
        "race condition example",
        "lock and context manager",
    ],

    "error_handling": [
        "bare except vs except Exception",
        "exception chaining with raise from",
        "finally always runs",
        "context manager __enter__ __exit__",
        "custom exception hierarchy",
        "try/except/else flow",
        "warnings module vs exceptions",
        "asserting with a message",
        "catching multiple exceptions in one line",
        "re-raising exceptions",
    ],

    "cs_fundamentals": [
        "stack vs heap memory",
        "pass by reference vs pass by value in Python",
        "recursion depth and sys.setrecursionlimit",
        "big O notation examples in Python code",
        "hash collision basics",
        "linked list node class",
        "binary tree node class",
        "graph as adjacency list",
        "in-order tree traversal",
        "dynamic programming with tabulation",
    ],

    "interview_classics": [
        "reverse a string without slicing",
        "check if string is palindrome",
        "find duplicates in a list",
        "flatten a nested list",
        "group anagrams",
        "two sum with a dict",
        "valid parentheses checker",
        "rotate a list left by k",
        "count word frequency",
        "longest common prefix",
    ],
}


def all_topics() -> list[tuple[str, str]]:
    """Return a flat list of (category, topic) tuples."""
    return [
        (category, topic)
        for category, topics in TOPIC_BANK.items()
        for topic in topics
    ]


def topics_by_category(category: str) -> list[str]:
    return TOPIC_BANK.get(category, [])


def category_names() -> list[str]:
    return list(TOPIC_BANK.keys())