#!/usr/bin/env python3
"""PreCompact hook: save the full session transcript, untouched, before Claude Code compacts it.

Reads the hook JSON from stdin (transcript_path, session_id, trigger). Writes to /Users/dc/dealroom/transcripts/:
  <time>-<session>-<trigger>.jsonl   exact copy of the session file (includes tool output, may hold secrets: mode 600)
  <time>-<session>-<trigger>.md      readable: every user message and assistant text, word for word; tool calls by name only
Never blocks compaction: any failure is reported on stderr and the hook exits 0.
"""
import json, os, shutil, sys, time

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "transcripts")

def text_of(content):
    if isinstance(content, str): return content
    parts = []
    for b in content or []:
        if not isinstance(b, dict): continue
        if b.get("type") == "text": parts.append(b.get("text", ""))
        elif b.get("type") == "tool_use": parts.append(f"[tool call: {b.get('name')}]")
    return "\n".join(parts)

def main():
    hook = json.load(sys.stdin)
    src = hook.get("transcript_path")
    if not src or not os.path.isfile(src): raise SystemExit(f"no transcript file: {src!r}")
    os.makedirs(OUT, mode=0o700, exist_ok=True)
    stem = f"{time.strftime('%Y%m%d-%H%M%S')}-{str(hook.get('session_id', 'session'))[:8]}-{hook.get('trigger', 'compact')}"
    raw = os.path.join(OUT, stem + ".jsonl")
    shutil.copyfile(src, raw); os.chmod(raw, 0o600)
    lines = [f"# Transcript saved before compaction ({hook.get('trigger', '?')})", f"Session {hook.get('session_id')}, saved {time.strftime('%Y-%m-%d %H:%M:%S')}.",
             "Exact copy including tool output: " + os.path.basename(raw), ""]
    with open(src, encoding="utf-8") as f:
        for line in f:
            try: d = json.loads(line)
            except ValueError: continue
            if d.get("type") not in ("user", "assistant"): continue
            m = d.get("message") or {}
            t = text_of(m.get("content")).strip()
            if t: lines += [f"## {'You' if d['type'] == 'user' else 'Claude'}  {d.get('timestamp', '')}", "", t, ""]
    md = os.path.join(OUT, stem + ".md")
    with open(md, "w", encoding="utf-8") as f: f.write("\n".join(lines))
    os.chmod(md, 0o600)
    print(f"saved {md}", file=sys.stderr)

if __name__ == "__main__":
    try: main()
    except BaseException as ex:
        print(f"save_transcript: {type(ex).__name__}: {ex}", file=sys.stderr)
    sys.exit(0)
