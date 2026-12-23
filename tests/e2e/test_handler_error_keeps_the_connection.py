"""An error while a message is handled drops that message only."""
from hivemind_bus_client import HiveMessage, HiveMessageType
from ovos_bus_client.message import Message

from .test_tornado_transport import _client, _wait


def _speak(text):
    return HiveMessage(HiveMessageType.BUS, Message("speak", {"utterance": text}))


def test_the_next_message_arrives_on_the_same_connection(tornado_server, monkeypatch):
    client = _client(tornado_server, useragent="handler-error")
    closes, handled = [], []
    client.emitter.on("close", lambda *_: closes.append(1))

    def handle(message, connection):
        handled.append(message.payload.data["utterance"])
        if len(handled) == 1:
            raise RuntimeError("boom")

    monkeypatch.setattr(tornado_server.listener, "handle_message", handle)
    client.emit(_speak("first"))
    assert _wait(lambda: handled)
    client.emit(_speak("second"))

    assert _wait(lambda: len(handled) == 2)
    assert handled == ["first", "second"]
    assert closes == []
    client.close()
