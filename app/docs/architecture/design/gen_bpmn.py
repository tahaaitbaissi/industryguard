# -*- coding: utf-8 -*-
"""Emit BPMN 2.0 XML: one laned deliverable and one flat file for rendering."""
from __future__ import annotations
from pathlib import Path
from xml.sax.saxutils import escape

from bpmn_specs import PROCESSES

OUT = Path(__file__).resolve().parent.parent / "sprint2" / "bpmn"
OUT.mkdir(parents=True, exist_ok=True)

HEAD = '''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                  id="Definitions_{pid}" targetNamespace="http://industryguard.emsi/bpmn">
  <bpmn:process id="{pid}" name="{name}" isExecutable="false">
'''
TAIL = '''  </bpmn:process>
</bpmn:definitions>
'''


def write_process(p, with_lanes=True):
    pid = p["id"]
    lines = [HEAD.format(pid=pid, name=escape(p["name"]))]
    if with_lanes:
        lines.append(f'    <bpmn:laneSet id="LaneSet_{pid}">')
        for lane in p["lanes"]:
            lid = "Lane_" + "".join(ch if ch.isalnum() else "_" for ch in lane)
            lines.append(f'      <bpmn:lane id="{lid}" name="{escape(lane)}">')
            for nid, _, _, ln in p["nodes"]:
                if ln == lane:
                    lines.append(f"        <bpmn:flowNodeRef>{nid}</bpmn:flowNodeRef>")
            lines.append("      </bpmn:lane>")
        lines.append("    </bpmn:laneSet>")

    incoming = {n[0]: [] for n in p["nodes"]}
    outgoing = {n[0]: [] for n in p["nodes"]}
    for fid, src, tgt, label in p["flows"]:
        outgoing[src].append(fid)
        incoming[tgt].append(fid)

    for nid, typ, name, lane in p["nodes"]:
        tag = {"start": "startEvent", "end": "endEvent", "task": "task",
               "userTask": "userTask", "serviceTask": "serviceTask",
               "exclusiveGateway": "exclusiveGateway"}[typ]
        attrs = f' id="{nid}" name="{escape(name)}"'
        lines.append(f"    <bpmn:{tag}{attrs}>")
        for f in incoming[nid]:
            lines.append(f"      <bpmn:incoming>{f}</bpmn:incoming>")
        for f in outgoing[nid]:
            lines.append(f"      <bpmn:outgoing>{f}</bpmn:outgoing>")
        lines.append(f"    </bpmn:{tag}>")

    for fid, src, tgt, label in p["flows"]:
        nm = f' name="{escape(label)}"' if label else ""
        lines.append(f'    <bpmn:sequenceFlow id="{fid}" sourceRef="{src}" '
                     f'targetRef="{tgt}"{nm} />')
    lines.append(TAIL)
    suffix = "" if with_lanes else "_flat"
    (OUT / f"{pid}_{p['name'].split()[0]}{suffix}.bpmn").write_text(
        "".join(lines), encoding="utf-8")
    return f"{pid}_{p['name'].split()[0]}{suffix}.bpmn"


if __name__ == "__main__":
    made = []
    for p in PROCESSES:
        made.append(write_process(p, with_lanes=True))
        made.append(write_process(p, with_lanes=False))
    print("\n".join(made))
