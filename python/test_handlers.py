import json
from collections import namedtuple

import arepl_jsonpickle as jsonpickle

import arepl_python_evaluator as python_evaluator


def test_namedtuple_values_are_shown_once():
    code = """
from collections import namedtuple
from typing import NamedTuple

Person = namedtuple("Person", "first_name last_name zip_code")

class Contact(NamedTuple):
    person: Person
    phones: list

contact = Contact(Person("Joe", "Schmoe", "93002"), [123])
pair = (1, 2)
"""
    result = python_evaluator.exec_input(python_evaluator.ExecArgs(code))
    variables = json.loads(result.userVariables)
    assert variables["contact"] == {
        "py/object": "__main__.Contact",
        "py/seq": [{"py/object": "__main__.Person", "py/seq": ["Joe", "Schmoe", "93002"]}, [123]],
    }
    assert variables["pair"] == {"py/tuple": [1, 2]}


def test_namedtuple_keeps_distinct_constructor_arguments():
    code = """
from collections import namedtuple

class Square(namedtuple("Dimensions", "width height")):
    def __new__(cls, side):
        return super().__new__(cls, side, side)

    def __getnewargs__(self):
        return (self.width,)

square = Square(3)
"""
    result = python_evaluator.exec_input(python_evaluator.ExecArgs(code))
    square = json.loads(result.userVariables)["square"]
    assert square["py/newargs"] == {"py/tuple": [3]}
    assert square["py/seq"] == [3, 3]


def test_namedtuple_keeps_constructor_arguments_with_references_enabled():
    Point = namedtuple("Point", "x y")
    point = json.loads(jsonpickle.encode(Point(1, 2), make_refs=True))
    assert point["py/newargs"] == {"py/tuple": [1, 2]}


def test_frame_handler():
    # I have a custom handler for frame (see https://github.com/Almenon/AREPL-backend/issues/26)
    # otherwise frame returns as simply "py/object": "__builtin__.frame"
    frame_code = """
import bdb

f = {}

class areplDebug(bdb.Bdb):
    # override
    def user_line(self,frame):
        global f
        f = frame

b = areplDebug()
b.run('x=1+5',{},{})
    """
    return_info = python_evaluator.exec_input(python_evaluator.ExecArgs(frame_code))
    vars = jsonpickle.decode(return_info.userVariables)
    # todo: assert == 1 once python 3.12.8 is released
    # (see https://github.com/python/cpython/issues/125422)
    assert type(vars["f"]["f_lineno"]) is int


def test_generator_handler():
    generator_code = """
def count(start=0):
    while True:
        yield start
        start += 1

counter = count()
    """
    return_info = python_evaluator.exec_input(python_evaluator.ExecArgs(generator_code))
    vars = jsonpickle.decode(return_info.userVariables)
    assert vars["counter"]["py/object"] == "builtins.generator"


def test_textio_handler():
    generator_code = """
with open(__file__, encoding='cp1252') as f:
    pass
    """
    return_info = python_evaluator.exec_input(python_evaluator.ExecArgs(generator_code, "", __file__))
    assert (
        '"f": {"py/object": "_io.TextIOWrapper", "write_through": false, "line_buffering": false, "errors": "strict", "encoding": "cp1252", "mode": "r"}'
        in return_info.userVariables
    )
