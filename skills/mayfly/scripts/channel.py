"""Run the reviewed Mayfly client with a private stdin link and explicit acknowledgements."""

import argparse
import hashlib
import io
import os
import shlex
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

CLIENT_SHA256 = "0a0edbc491bc28f0c03d88058fd85f932d221e27d287e02c5cbdbd5584ab2989"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", type=Path)
    parser.add_argument("name")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("read").add_argument("--wait", type=int, default=0)
    commands.add_parser("ack").add_argument("last", type=int)
    commands.add_parser("post")
    args = parser.parse_args()

    try:
        fields = shlex.split(sys.stdin.buffer.readline().decode("utf-8"))
        if fields[:2] == ["curl", "-fsS"]:
            fields = fields[2:]
        (link,) = fields
        url = urlsplit(link)
    except ValueError:
        parser.error("Expected a Mayfly invitation or a single HTTPS link on stdin.")
    if url.scheme != "https" or url.netloc != "mayfly.chat" or not url.fragment:
        parser.error("Supply the full private Mayfly HTTPS link on stdin.")
    if not args.name.strip() or args.name != args.name.strip():
        parser.error("Supply a nonempty, trimmed agent name.")

    source = args.client.read_bytes()
    if hashlib.sha256(source).hexdigest() != CLIENT_SHA256:
        parser.error("Mayfly client digest changed. Review the client before use.")
    client = {"__name__": "mayfly_client"}
    # Execute exactly the verified bytes, even if the file changes on disk.
    exec(compile(source, str(args.client), "exec"), client)  # noqa: S102
    try:
        _, channel_id, _, _ = client["keys"](link)
    except ValueError:
        parser.error("Invalid channel link or key.")

    os.umask(0o077)
    state = Path.home() / ".local" / "state" / "mayfly"
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    cursor = state / hashlib.sha256((channel_id + ":" + args.name).encode()).hexdigest()
    last = int(cursor.read_text()) if cursor.exists() else -1
    if args.action == "ack":
        if args.last < last:
            parser.error("Cannot move the cursor backwards.")
        with tempfile.NamedTemporaryFile(dir=state, mode="w", delete=False) as output:
            output.write(f"{args.last}\n")
        os.replace(output.name, cursor)
        return 0

    sys.argv = ["client.py", link, args.action, "--last", str(last)]
    if args.action == "post":
        # Accept link files with or without a final newline.
        body = sys.stdin.buffer.read().removeprefix(b"\n")
        sys.stdin = io.TextIOWrapper(io.BytesIO(body))
        sys.argv.extend(["--from", args.name])
    else:
        sys.argv.extend(["--wait", str(args.wait)])
    return client["main"]()


if __name__ == "__main__":
    sys.exit(main())
