"""Swarmboard CLI writer for the blackboard form's existing thread mirror."""
import re

from ..swarmboard import Swarmboard
from ..vboard.model import PROFILE_RE


class SwarmboardWriter:
    def __init__(self, profile: str):
        if not re.fullmatch(PROFILE_RE, profile):
            raise ValueError("Swarmboard needs a profile starting with a letter, up to 32 letters, digits or dashes")
        self.profile = profile
        self.board = Swarmboard.discover()
        if self.board is None:
            raise ValueError("Enable and install Swarmboard to use --swarmboard-as")

    def post(self, channel, text, **metadata):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*", channel):
            raise ValueError("Invalid Swarmboard channel")
        return self._write("post", channel, text, **metadata)

    def reply(self, message_id, text, **metadata):
        return self._write("reply", message_id, text, **metadata)

    def _write(self, verb, target, text, *, labels, idempotency_key):
        args = [verb, target, "--no-sync", "--file", "-", "--id", idempotency_key]
        for name, value in labels.items():
            args.extend(["--label", f"{name}={value}"])
        message = self.board.call(self.profile, *args, input_text=text)
        if not re.fullmatch(r"[1-9][0-9]*", str(message.get("id", ""))):
            raise ValueError("Swarmboard response lacks a message ID")
        return {"message": message}
