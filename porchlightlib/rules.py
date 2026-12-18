"""OpenSnitch rules for a group: the group's own match (carrier, system: their programs) or the one app's path.
Allowed groups get an "always" allow rule, so the daemon stops asking; a deny replaces it (same name)."""
import re, time
from opensnitch.proto import ui_pb2


def name_for(gid):
    return "porchlight-" + re.sub(r"[^a-z0-9]+", "-", gid.lower()).strip("-")


def make(gid, match, path, action):
    """match: (operand, regexp) for a whole group, or None = this one program (path)."""
    if match:
        op = ui_pb2.Operator(type="regexp", operand=match[0], data=match[1], sensitive=False)
    else:
        op = ui_pb2.Operator(type="simple", operand="process.path", data=path, sensitive=False)
    return ui_pb2.Rule(created=int(time.time()), name=name_for(gid), description="Porchlight: " + gid, enabled=True,
                       precedence=action == "deny", nolog=False, action=action, duration="always", operator=op)


def change(rule):
    """The command that makes the daemon store a rule (replacing one with the same name)."""
    return ui_pb2.Notification(id=int(time.time() * 1000) & 0x7fffffff, clientName="porchlight", serverName="",
                               type=ui_pb2.CHANGE_RULE, data="", rules=[rule])
