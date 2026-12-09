from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from pyforth import API_VERSION, Limits, VM
from pyforth.errors import (BusyError, ForthError, HostFailure, ResourceLimit,
                            StackUnderflow, SyntaxFault, TypeMismatch, UnknownWord)


def test_unicode_and_typed_literals():
    vm = VM()
    vm.load(r': MiXeD "سلام\nİstanbul English" [true,false,null] {"a":1} ;')
    assert vm.call("MIXED", []) == ["سلام\nİstanbul English", [1, 0, None], {"a": 1}]
    assert vm.run("-2.5 +1e1 + true + false +") == [8.5]


@pytest.mark.parametrize("a", [-11, -1, 0, 5, 12])
@pytest.mark.parametrize("b", [-4, -1, 1, 3])
def test_arithmetic_invariants(a, b):
    vm = VM()
    q, = vm.call("//", [a, b])
    r, = vm.call("mod", [a, b])
    assert (q, r) == divmod(a, b)
    assert a == b * q + r
    assert vm.call("/", [a, b]) == [a / b]


def test_nested_flow_and_recursion():
    vm = VM()
    vm.load("""
    : factorial dup 2 < if drop 1 else dup 1 - factorial * then ;
    : run 0 3 times 2 times 1 + repeat repeat
          begin 1 - dup 2 = until factorial ;
    """)
    assert vm.call("run", []) == [2]
    assert vm.call("factorial", [6]) == [720]
    assert vm.run("0 times 1 repeat 1 if 0 if 2 else 3 then else 4 then") == [3]


@pytest.mark.parametrize("source", [
    ': x "bad ;', ': x [1,] ;', ': x {"z":1,"z":2} ;', ': x "x"dup ;',
    ': x if ;', ': x else ;', ': x begin repeat ;', ': x times until ;',
    ': x if else else then ;', ': x : y ; ;', ': x 1', '3', 'local 2',
])
def test_malformed_atomic(source):
    vm = VM()
    vm.load(": kept 4 ;")
    with pytest.raises(SyntaxFault) as failure:
        vm.load(": partial 1 ;\n" + source, "bad.fs")
    assert failure.value.location.filename == "bad.fs"
    assert failure.value.location.line == 2
    with pytest.raises(UnknownWord):
        vm.call("partial", [])
    assert vm.call("kept", []) == [4]


def test_unreachable_reference_and_runtime_location():
    vm = VM()
    with pytest.raises(UnknownWord) as err:
        vm.load(": bad false if\n missing then ;", "bad.fs")
    assert str(err.value).startswith("bad.fs:2:2:")
    vm.load(": short\n + ;", "run.fs")
    with pytest.raises(StackUnderflow) as err:
        vm.call("short", [4])
    assert str(err.value).startswith("run.fs:2:2:")


def test_immutable_collections_truth_and_types():
    vm = VM()
    assert vm.run('[] dup 1 append {} dup "x" 2 put') == [[], [1], {}, {"x": 2}]
    for token in ('""', '[]', '{}', 'false', 'null', '0.0'):
        assert vm.run(f"{token} if 1 else 2 then") == [2]
    for source in ('1 "1" +', '[] 0 get', '1 0 mod', '-1 times repeat'):
        with pytest.raises(ForthError):
            vm.run(source)


def test_api_and_boundaries():
    assert API_VERSION == 1
    vm = VM()
    seen = []
    vm.register("collect", lambda a, b: seen.append((a, b)), inputs=2, outputs=0)
    vm.register("pair", lambda a: (a, a), inputs=1, outputs=2)
    value = {"title": ["Türkçe"]}
    vm.load(": consume pair collect ;")
    assert vm.call("consume", [value]) == []
    seen[0][0]["title"].clear()
    assert seen[0][1] == value == {"title": ["Türkçe"]}
    result = vm.call("pair", [value])
    result[0]["title"].clear()
    assert result[1] == value
    vm.register("empty", lambda: None, inputs=0, outputs=1)
    assert vm.call("empty", []) == [None]
    with pytest.raises(UnknownWord):
        VM().call("consume", [])


@pytest.mark.parametrize(("result", "count", "error"), [
    (1, 0, HostFailure), ([1, 2], 2, HostFailure), ((1,), 2, HostFailure),
    (object(), 1, TypeMismatch), (float("nan"), 1, TypeMismatch),
    ({1: 2}, 1, TypeMismatch), ((1,), 1, TypeMismatch),
])
def test_native_result_validation(result, count, error):
    vm = VM()
    vm.register("bad", lambda: result, inputs=0, outputs=count)
    with pytest.raises(error):
        vm.call("bad", [])


def test_failed_native_is_isolated():
    def fail(arg):
        arg.clear()
        raise ValueError("private payload")

    vm = VM()
    vm.register("bad", fail, inputs=1, outputs=1)
    vm.load(": test bad ;", "native.fs")
    args = [[1]]
    with pytest.raises(HostFailure) as failure:
        vm.call("test", args)
    assert str(failure.value) == "native.fs:1:8: native handler failed"
    assert args == [[1]]


def test_resource_limits():
    vm = VM(Limits(max_steps=30, max_stack=4, max_call_depth=4,
                   max_source=150, max_value=32))
    vm.load(": self self ; : forever begin false until ;")
    for name in ("self", "forever"):
        with pytest.raises(ResourceLimit):
            vm.call(name, [])
    for source in ("0 1 2 3 4", '"longlonglonglonglong" dup [] swap append swap append',
                   " " * 151, '1 10 times dup * 100 + repeat'):
        with pytest.raises(ResourceLimit):
            vm.run(source)
    cycle = []
    cycle.append(cycle)
    with pytest.raises(TypeMismatch):
        vm.call("dup", [cycle])
    with pytest.raises(ResourceLimit):
        vm.call("dup", ["x" * 64])


def test_parallel_instances_and_busy_vm():
    vm = VM()
    entered, release = Event(), Event()

    def block():
        entered.set()
        assert release.wait(5)

    vm.register("block", block, inputs=0, outputs=0)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending = pool.submit(vm.call, "block", [])
        try:
            assert entered.wait(5)
            with pytest.raises(BusyError):
                vm.load(": x 1 ;")
            assert list(pool.map(lambda n: VM().call("+", [1, n]), range(4))) == [[1], [2], [3], [4]]
        finally:
            release.set()
        assert pending.result() == []


def test_pipeline_contract():
    vm = VM()
    catalog = {"greeting": {"title": "سلام İstanbul", "tags": ["English"]}}
    vm.register("lookup", catalog.get, inputs=1, outputs=1)
    vm.load(': enrich "id" get lookup "status" "ready" put ;')
    assert vm.call("enrich", [{"id": "greeting"}]) == [
        {"title": "سلام İstanbul", "tags": ["English"], "status": "ready"}]
    assert "status" not in catalog["greeting"]


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), object(), "\ud800"])
def test_bad_arguments(value):
    with pytest.raises(TypeMismatch):
        VM().call("dup", [value])
