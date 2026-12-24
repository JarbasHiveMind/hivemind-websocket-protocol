"""``ask_alive`` over a real Tornado server: is the peer still there?

A peer that reads its socket answers a ping by itself, and each message that
it sends is a sign of life too. A peer that is gone
without a close, as after a Wi-Fi drop, leaves the socket open and answers
nothing; a client that never reads stands in for it.
"""
import queue
import threading
import time

import pybase64
import pytest
import websocket as ws_client

from hivemind_websocket_protocol import HiveMindTornadoWebSocket

NEVER = 600.0  # a limit that no test reaches


@pytest.fixture
def connect(tornado_server, monkeypatch):
    """Open a socket and return it with the connection the server made for it."""
    opened = queue.Queue()
    original_open = HiveMindTornadoWebSocket.open

    def recording_open(self):
        original_open(self)
        opened.put(self.client)

    monkeypatch.setattr(HiveMindTornadoWebSocket, "open", recording_open)
    auth = pybase64.b64encode(
        f"raw:{tornado_server.api_key}".encode()).decode("ascii")
    sockets = []

    def _connect():
        sock = ws_client.create_connection(
            f"{tornado_server.url}/?authorization={auth}", timeout=5)
        sockets.append(sock)
        client = opened.get(timeout=5)
        # until open() returned, the server can read a frame of the peer
        # before it runs a question that was asked first
        _fence()
        return sock, client

    yield _connect
    for sock in sockets:
        sock.shutdown()


def _read_until_ping(sock):
    """Read as a client does: this answers the ping with a pong."""
    while sock.recv_data(control_frame=True)[0] != ws_client.ABNF.OPCODE_PING:
        pass


def _fence(delay=0.0):
    """Wait until the IOLoop ran everything that was due before ``delay``."""
    done = queue.Queue()
    loop = HiveMindTornadoWebSocket.loop
    loop.add_callback(lambda: loop.call_later(delay, done.put, True))
    assert done.get(timeout=5)


def test_a_peer_that_reads_is_alive(connect):
    sock, client = connect()
    answers = queue.Queue()

    client.ask_alive(NEVER, answers.put)
    _read_until_ping(sock)

    assert answers.get(timeout=5) is True


def test_a_silent_peer_is_not_alive(connect):
    _sock, client = connect()
    answers = queue.Queue()

    client.ask_alive(0.05, answers.put)

    assert answers.get(timeout=5) is False


def test_a_question_has_one_answer(connect):
    sock, client = connect()
    answers = queue.Queue()

    client.ask_alive(2.0, answers.put)
    _read_until_ping(sock)
    assert answers.get(timeout=5) is True
    _fence(2.5)  # past the time limit of the question and its read time

    assert answers.empty()


def test_a_close_answers_at_once_and_after_the_core_knows(
        connect, tornado_server, monkeypatch):
    sock, client = connect()
    events = queue.Queue()
    disconnected = tornado_server.listener.handle_client_disconnected
    monkeypatch.setattr(
        tornado_server.listener, "handle_client_disconnected",
        lambda c: (disconnected(c), events.put("core knows")))

    client.ask_alive(NEVER, events.put)
    _fence()
    sock.shutdown()

    assert events.get(timeout=5) == "core knows"
    assert events.get(timeout=5) is False


def test_a_closed_connection_is_not_alive(connect, tornado_server, monkeypatch):
    sock, client = connect()
    closed = queue.Queue()
    disconnected = tornado_server.listener.handle_client_disconnected
    monkeypatch.setattr(
        tornado_server.listener, "handle_client_disconnected",
        lambda c: (disconnected(c), closed.put(True)))
    sock.shutdown()
    assert closed.get(timeout=5)
    answers = queue.Queue()

    client.ask_alive(NEVER, answers.put)

    assert answers.get(timeout=5) is False


def test_two_questions_and_other_peers_do_not_wait(connect):
    """One silent peer holds up nobody: the server serves the others while the
    question to it is open."""
    _silent, silent_client = connect()
    first, second = queue.Queue(), queue.Queue()
    silent_client.ask_alive(NEVER, first.put)
    silent_client.ask_alive(0.05, second.put)

    sock, client = connect()
    answers = queue.Queue()
    client.ask_alive(NEVER, answers.put)
    _read_until_ping(sock)

    assert answers.get(timeout=5) is True
    assert second.get(timeout=5) is False
    assert first.empty()


def test_a_message_is_a_sign_of_life(connect):
    """A peer that is busy with its own work can send and not read."""
    sock, client = connect()
    answers = queue.Queue()

    client.ask_alive(NEVER, answers.put)
    sock.send("not a pong")

    assert answers.get(timeout=5) is True


@pytest.mark.parametrize("sign_of_life", ["pong", "message"])
def test_a_blocked_server_loop_reads_before_it_answers(connect, sign_of_life):
    """The answer of the peer waits in the socket while the loop is blocked
    past the time limit of the question."""
    limit = 0.2
    sock, client = connect()
    answers = queue.Queue()
    peer_answered = threading.Event()

    def block():
        assert peer_answered.wait(timeout=5)
        # the fault: nothing else runs, and the limit and the read time pass
        time.sleep(limit + 0.5)

    client.ask_alive(limit, answers.put)
    HiveMindTornadoWebSocket.loop.add_callback(block)
    if sign_of_life == "pong":
        _read_until_ping(sock)
    else:
        sock.send("not a pong")
    peer_answered.set()

    assert answers.get(timeout=5) is True


@pytest.mark.parametrize("late", ["pong", "message"])
def test_a_refused_connection_that_still_sends_is_not_alive(connect, late):
    sock, client = connect()
    handler = client.ask_alive.__self__
    answers = queue.Queue()

    def refuse_then_receive():
        client.disconnect(1008, "refused")
        if late == "pong":
            handler.on_pong(b"")
        else:
            handler.on_message("a frame that was on its way")

    client.ask_alive(NEVER, answers.put)
    _fence()
    handler.loop.add_callback(refuse_then_receive)
    _fence()
    sock.shutdown()

    assert answers.get(timeout=5) is False


def test_an_answer_that_raises_stops_nothing(connect):
    """Each question belongs to another connection, and none of them may close
    the healthy one."""
    sock, client = connect()
    answers = queue.Queue()

    def fail(alive):
        raise RuntimeError("the core failed")

    client.ask_alive(NEVER, fail)
    client.ask_alive(NEVER, answers.put)
    _read_until_ping(sock)
    assert answers.get(timeout=5) is True
    client.ask_alive(NEVER, answers.put)
    _fence()  # the pong to an earlier ping must not arrive before the question
    _read_until_ping(sock)

    assert answers.get(timeout=5) is True


def test_equal_answers_are_two_questions(connect):
    """``answers.put`` is a new object each time, and equal to the last one."""
    sock, client = connect()
    answers = queue.Queue()

    client.ask_alive(0.05, answers.put)
    client.ask_alive(NEVER, answers.put)

    assert answers.get(timeout=5) is False
    _read_until_ping(sock)
    assert answers.get(timeout=5) is True


def test_the_same_answer_twice_is_two_questions(connect):
    """The time limit of one question does not end the other one."""
    sock, client = connect()
    answers = queue.Queue()
    answer = answers.put

    client.ask_alive(0.05, answer)
    client.ask_alive(NEVER, answer)

    assert answers.get(timeout=5) is False
    _fence()
    assert answers.empty()
    _read_until_ping(sock)
    assert answers.get(timeout=5) is True
