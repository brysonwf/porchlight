"""The OpenSnitch UI service (the daemon connects to unix:///tmp/osui.sock). Every new connection is allowed
("allow until something is denied"), written to the catalog, and the first one of each group raises a
swipe-down notification with Deny. A deny (notification or window) becomes a deny rule pushed to the daemon."""
import ipaddress, os, queue, threading, time
from opensnitch.proto import ui_pb2, ui_pb2_grpc
from . import catalog, rules, who


def direction(conn):
    """"in" when the far end opened it (our side is a local listening port), else "out"."""
    try:
        if conn.src_port and conn.dst_port and ipaddress.ip_address(conn.dst_ip).is_private and conn.src_port < conn.dst_port:
            return "in"
    except ValueError:
        pass
    return "out"


SEEN_EVERY = 10      # seconds between writes of seen.json (the daemon reports every second)


class Service(ui_pb2_grpc.UIServicer):
    def __init__(self, on_new):
        self.groups = who.load_groups()
        self.on_new = on_new            # (gid, title, host, why) -> shows a notification (main loop)
        self.commands = queue.Queue()   # Notification commands for the daemon
        self.known = {}                 # gid -> (match, path)
        self.lock = threading.Lock()
        self.seen = catalog.seen()      # gid -> {"last": time, "count": n}
        self.seen_changed, self.seen_saved = False, 0.0

    def count(self, events):
        """The daemon's report of connections its rules already answered: when each group last connected, how often."""
        with self.lock:
            if events:
                gids = {rules.name_for(gid): gid for gid in catalog.decisions()}
                for e in events:
                    gid = gids.get(e.rule.name)
                    if gid is None or e.rule.action != "allow":     # someone else's rule, or it never got out
                        continue
                    when = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(e.unixnano / 1e9 if e.unixnano else None))
                    s = self.seen.setdefault(gid, {"last": when, "count": 0})
                    s["last"] = max(s["last"], when)
                    s["count"] += 1
                    self.seen_changed = True
            if self.seen_changed and time.monotonic() - self.seen_saved >= SEEN_EVERY:
                catalog.save_seen(self.seen)
                self.seen_changed, self.seen_saved = False, time.monotonic()

    def Ping(self, request, context):
        try:
            self.count(request.stats.events)
        except Exception as e:          # bookkeeping must never cost the firewall its answer
            print("could not count connections:", e, flush=True)
        return ui_pb2.PingReply(id=request.id)

    def Subscribe(self, request, context):
        print("daemon connected: %s %s" % (request.name, request.version), flush=True)
        return request

    def PostAlert(self, request, context):
        return ui_pb2.MsgResponse(id=request.id)

    def Notifications(self, replies, context):
        threading.Thread(target=lambda: [None for _ in replies], daemon=True).start()
        while context.is_active():
            try:
                yield self.commands.get(timeout=1)
            except queue.Empty:
                continue

    def AskRule(self, conn, context):
        gid, title, why, match = who.classify(conn, self.groups)
        if gid == "unknown":                      # each unknown program is its own entry (its own rule)
            gid = "unknown:" + os.path.basename(conn.process_path)
        app = (who.app_for(conn) or (None,))[0] or os.path.basename(conn.process_path)
        decided = catalog.decisions().get(gid, {}).get("action")
        action = "deny" if decided == "deny" else "allow"
        with self.lock:
            self.known[gid] = (match, conn.process_path)
        catalog.record({"group": gid, "title": title, "app": app, "path": conn.process_path,
                        "host": conn.dst_host or conn.dst_ip, "ip": conn.dst_ip, "port": conn.dst_port,
                        "protocol": conn.protocol, "direction": direction(conn), "action": action})
        if decided is None:
            catalog.decide(gid, "allow", title)
            catalog.ask(gid)
            self.on_new(gid, title, conn.dst_host or conn.dst_ip, why)
        return rules.make(gid, match, conn.process_path, action)

    def set_action(self, gid, action):
        """Deny (or allow again) a group: remember it and push the rule to the daemon."""
        catalog.decide(gid, action)
        catalog.answered(gid)
        with self.lock:
            match, path = self.known.get(gid) or who.remembered(gid, self.groups, catalog.load(limit=1000000))
        if match or path:
            self.commands.put(rules.change(rules.make(gid, match, path, action)))
        print("%s -> %s" % (gid, action), flush=True)
