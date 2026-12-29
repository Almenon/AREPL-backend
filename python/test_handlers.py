import json
import os

import arepl_jsonpickle as jsonpickle

import arepl_python_evaluator as python_evaluator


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


def test_stat_result_handler():
    args = python_evaluator.ExecArgs("import os\ninfo = os.stat(__file__)", filePath=__file__)
    info = json.loads(python_evaluator.exec_input(args).userVariables)["info"]
    expected = os.stat(__file__)

    assert info["py/object"] == "os.stat_result"
    assert info["st_mode"] == expected.st_mode
    assert info["st_size"] == expected.st_size
    assert info["st_mtime"] == expected.st_mtime
    assert int(info["st_mtime_ns"]) == expected.st_mtime_ns
    assert "py/newargs" not in info
    assert "py/seq" not in info


def test_stat_result_preserves_large_identifiers_in_javascript():
    code = "import os\ninfo = os.stat_result((0, 2**53 + 1, 0, 1, 0, 0, 3, 1, 2, 3))"
    info = json.loads(python_evaluator.exec_input(python_evaluator.ExecArgs(code)).userVariables)["info"]
    assert info["st_ino"] == "9007199254740993"
    assert info["st_size"] == 3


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
