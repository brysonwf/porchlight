"""The tray icon opens the window from the background part, in one program with gRPC and a connected firewall. A start that forks
hangs there for ever (seen on a phone, 2026-12-28). Needs python3-grpcio."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRY = """
import os, sys, threading, time
from concurrent import futures
import grpc
sys.path.insert(0, sys.argv[1])
from porchlightlib import trayicon
def echo(asked, _context):
    yield from asked
class Any(grpc.GenericRpcHandler):
    def service(self, _details):
        return grpc.stream_stream_rpc_method_handler(echo)
where = "unix://" + sys.argv[2] + "/sock"
server = grpc.server(futures.ThreadPoolExecutor(4))
server.add_generic_rpc_handlers((Any(),)); server.add_insecure_port(where); server.start()
hold = threading.Event()
def asks():
    yield b"x"
    hold.wait(20)
answers = grpc.insecure_channel(where).stream_stream("/a/b")(asks())
next(answers)
trayicon.shutil.which = lambda _name: None
trayicon.open_window()
for _ in range(50):
    if os.path.exists(sys.argv[2] + "/opened"):
        print("all good", flush=True)
        break
    time.sleep(.1)
os._exit(0)
"""


@unittest.skipUnless(importlib.util.find_spec("grpc"), "needs python3-grpcio")
class ForkTest(unittest.TestCase):
    def test_the_window_opens_beside_grpc(self):
        t = tempfile.mkdtemp()
        with open(f"{t}/porchlight", "w", encoding="utf-8") as f:
            f.write(f"#!/bin/sh\n: > {t}/opened\n")
        os.chmod(f"{t}/porchlight", 0o755)
        env = dict(os.environ, PATH=t + ":" + os.environ["PATH"])
        done = subprocess.run([sys.executable, "-B", "-c", TRY, os.path.join(HERE, ".."), t], env=env, capture_output=True, text=True,
                              timeout=20)
        self.assertIn("all good", done.stdout, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
