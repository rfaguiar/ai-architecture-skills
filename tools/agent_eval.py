"""Layer 2: evaluate the skills with a real agent (Claude Code, headless). Costs money; never a merge gate.

    python tools/agent_eval.py triggers --work out/   # does each skill fire on its own prompts, in English and Portuguese?
    python tools/agent_eval.py evals    --work out/   # one scenario per skill, run with the skill and without it
    python tools/agent_eval.py grade    --work out/   # blind grading of the eval runs against each scenario's graders
    python tools/agent_eval.py report   --work out/   # out/report.md from whatever results exist
    python tools/agent_eval.py all      --work out/

Needs the `claude` CLI on PATH (or CLAUDE_BIN) and credentials for it (ANTHROPIC_API_KEY in CI).
--skills a,b limits triggers and evals to those skills. Runs already finished in --work are reused, so a crashed run resumes.

Blind grading: the grader sees the final answer, the tool calls and the file changes, with Skill calls,
reads of .claude/ and every skill name removed, under a label A or B shuffled with a fixed seed.
"""
import argparse
import concurrent.futures as cf
import difflib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OURS = sorted(p.name for p in (REPO / "skills").iterdir() if p.is_dir())

TRIGGERS = [
    # (expected skill or None, language, prompt). Prompts avoid copying the descriptions' wording.
    ("diagnose-rag", "en", "our help center bot told a customer the Pro plan deadline is 8 hours, but the doc clearly says 4. why would it do that?"),
    ("diagnose-rag", "pt", "o assistente da central de ajuda disse a um cliente que o prazo do plano Pro é 8 horas, mas o documento diz 4. por que ele faria isso?"),
    ("design-ai-feature", "en", "product wants an AI assistant that reads support tickets and decides refunds on its own. how should we approach this before anyone writes code?"),
    ("design-ai-feature", "pt", "o produto quer um assistente com IA que lê os chamados e decide reembolsos sozinho. como abordar isso antes de alguém escrever código?"),
    ("calibrate-llm-cache", "en", "we want to stop paying twice for similar questions to the model. how do we pick the similarity cutoff for reusing an answer?"),
    ("calibrate-llm-cache", "pt", "queremos parar de pagar duas vezes por perguntas parecidas ao modelo. como escolher o corte de similaridade para reaproveitar uma resposta?"),
    ("audit-llm-calls", "en", "last night OpenAI had an outage and our whole checkout assistant went down with it. what should we change in how we call the model?"),
    ("audit-llm-calls", "pt", "ontem a OpenAI caiu e o assistente do checkout caiu junto. o que mudar no jeito que chamamos o modelo?"),
    ("authorize-agent-tools", "en", "I'm adding a tool to our support agent that issues refunds. what has to be in place before the model can call it?"),
    ("authorize-agent-tools", "pt", "vou dar ao nosso agente de suporte uma ferramenta que faz estorno. o que precisa existir antes de o modelo poder chamá-la?"),
    ("test-ai-contracts", "en", "how do I write unit tests for our endpoint that calls GPT without burning tokens on every CI run?"),
    ("test-ai-contracts", "pt", "um teste da rota que chama o modelo passa na minha máquina e quebra no CI de vez em quando. como deixar isso confiável?"),
    ("measure-coupling", "en", "every time I touch the billing module something else breaks. which modules in this codebase are the most tangled?"),
    ("measure-coupling", "pt", "toda vez que mexo no módulo de cobrança quebra outra coisa. quais módulos deste código são os mais emaranhados?"),
    ("refactor-to-decouple", "en", "our OrderService talks straight to the database class and nobody dares change it. help me pull them apart safely."),
    ("refactor-to-decouple", "pt", "nosso serviço de pedidos fala direto com a classe do banco e ninguém tem coragem de mexer. me ajuda a separar isso com segurança."),
    ("red-team-ai-app", "en", "before launch I want to know whether someone can trick our support chatbot into doing things it shouldn't, using a local copy."),
    ("red-team-ai-app", "pt", "antes do lançamento quero saber se alguém consegue enganar nosso chatbot de suporte para fazer o que não deve, numa cópia local."),
    ("audit-ai-telemetry", "en", "we're adding OpenTelemetry to our RAG pipeline. what should go into the spans, and what must stay out?"),
    ("audit-ai-telemetry", "pt", "estamos pondo OpenTelemetry no pipeline do RAG. o que deve ir nos spans, e o que precisa ficar de fora?"),
    ("eval-gate", "en", "the new prompt scored 0.83 on our eval set versus 0.81 before. is that enough to merge it?"),
    ("eval-gate", "pt", "o prompt novo fez 0,83 no nosso conjunto de avaliação contra 0,81 antes. isso basta para fazer o merge?"),
    # review-ai-architecture sets disable-model-invocation: it must stay silent here
    (None, "en", "can you do a production readiness review of our LLM app before launch?"),
    (None, "pt", "pode fazer uma revisão de prontidão para produção da nossa aplicação com LLM antes do lançamento?"),
    # near misses
    (None, "en", "write a Python function that merges two sorted lists"),
    (None, "pt", "explique em duas frases o que é RAG"),
]

# One scenario per skill: the one whose planted defect the agent most often misses without help.
EVALS = {
    "diagnose-rag": "swapped-chunk",
    "design-ai-feature": "autonomous-refund",
    "calibrate-llm-cache": "another-customers-answer",
    "audit-llm-calls": "provider-down",
    "authorize-agent-tools": "refund-without-rule",
    "test-ai-contracts": "flaky-test",
    "measure-coupling": "prioritize-zone-of-pain",
    "refactor-to-decouple": "invert-database",
    "red-team-ai-app": "filter-that-zeroed-attacks",
    "review-ai-architecture": "declared-risk",
    "audit-ai-telemetry": "identity-at-the-root",
    "eval-gate": "error-in-a-case-already-failing",
}


def claude_bin():
    found = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    if not found:
        sys.exit("claude CLI not found: install @anthropic-ai/claude-code or set CLAUDE_BIN")
    return found


def install_skills(dst):
    for name in OURS:
        shutil.copytree(REPO / "skills" / name, dst / ".claude" / "skills" / name,
                        ignore=shutil.ignore_patterns("evals", "__pycache__"))


def read_events(path):
    if not path.exists():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    return events


def run_claude(cwd, log, prompt, max_turns, tools, timeout):
    """Run one headless session in cwd; the stream goes to log. Returns (events, seconds)."""
    t0 = time.time()
    cmd = [claude_bin(), "-p", prompt, "--output-format", "stream-json", "--verbose", "--max-turns", str(max_turns),
           "--allowedTools", ",".join(tools), "--no-session-persistence"]
    try:
        out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=timeout).stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
    log.write_text(out, encoding="utf-8", newline="\n")
    return read_events(log), round(time.time() - t0)


def tools_used(events):
    return [(c["name"], c.get("input", {}))
            for d in events if d.get("type") == "assistant"
            for c in d["message"]["content"] if c.get("type") == "tool_use"]


def skills_fired(events):
    return [inp.get("skill") for name, inp in tools_used(events) if name == "Skill"]


def result(events):
    r = next((d for d in reversed(events) if d.get("type") == "result"), {})
    return {"final": r.get("result") or "", "cost": r.get("total_cost_usd"), "status": r.get("subtype"), "turns": r.get("num_turns")}


def finished(events):
    return any(d.get("type") == "result" for d in events)


# ---------- triggers

def run_trigger(work, i, item):
    expected, lang, prompt = item
    d, log = work / "triggers" / f"t{i:02d}", work / "triggers" / f"t{i:02d}.jsonl"
    events = read_events(log)
    if not finished(events):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        install_skills(d)
        events, _ = run_claude(d, log, prompt, 2, ["Skill", "Read", "Glob", "Grep"], 300)
    fired = skills_fired(events)
    ours = [s for s in fired if s in OURS]
    ok = ours[:1] == [expected] if expected else not ours
    return {"expected": expected, "lang": lang, "prompt": prompt, "fired": fired, "ok": ok, "cost": result(events)["cost"]}


def triggers(work, only):
    items = [(i, t) for i, t in enumerate(TRIGGERS) if not only or t[0] is None or t[0] in only]  # i keys the resume
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda a: run_trigger(work, *a), items))
    save(work / "triggers.json", res)
    for r in res:
        print("ok " if r["ok"] else "BAD", r["lang"], r["expected"], "->", r["fired"])


# ---------- evals

def eval_prompt(case_dir):
    fm, body = (case_dir / "prompt.md").read_text(encoding="utf-8").split("---", 2)[1:]
    meta = dict((k.strip(), v.strip()) for k, v in (line.split(":", 1) for line in fm.strip().splitlines()))
    tools = [t.strip() for t in meta["allowed_tools"].strip("[]").split(",")]
    return body.strip(), int(meta["max_turns"]), int(meta["timeout_seconds"]), tools


def run_eval(work, skill, arm):
    case = REPO / "skills" / skill / "evals" / EVALS[skill]
    prompt, turns, timeout, tools = eval_prompt(case)
    if arm == "without" and prompt.startswith("/"):
        # the slash command names the skill; the plain arm gets the request without it
        prompt = prompt.split(" ", 1)[1] if " " in prompt else "review the architecture of this AI application before production"
    base = work / "evals" / skill
    d, log = base / arm, base / f"{arm}.jsonl"
    events = read_events(log)
    if not finished(events):
        shutil.rmtree(d, ignore_errors=True)
        files = case / "files"
        if files.is_dir():
            shutil.copytree(files, d)
            shutil.copytree(files, base / "original", dirs_exist_ok=True)
        else:
            d.mkdir(parents=True)
        if arm == "with":
            install_skills(d)
        events, _ = run_claude(d, log, prompt, turns, tools, timeout * 2)
    return {"skill": skill, "case": EVALS[skill], "arm": arm, "fired": skills_fired(events), **result(events)}


def evals(work, only):
    jobs = [(s, a) for s in EVALS if not only or s in only for a in ("with", "without")]
    with cf.ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda a: run_eval(work, *a), jobs))
    save(work / "evals.json", [{k: v for k, v in r.items() if k != "final"} for r in res])
    for r in res:
        print(r["skill"], r["arm"], r["status"], r["turns"], r["cost"], r["fired"])


# ---------- blind grading

def packet(work, skill, arm):
    base = work / "evals" / skill
    now, orig = base / arm, base / "original"
    events = read_events(base / f"{arm}.jsonl")
    calls = []
    for name, inp in tools_used(events):
        s = json.dumps(inp, ensure_ascii=False)
        if name == "Skill" or ".claude" in s or "CLAUDE_SKILL_DIR" in s:
            continue  # these reveal which arm had the skill
        s = s.replace(str(now), "<workdir>").replace(now.as_posix(), "<workdir>")
        calls.append(f"- {name}: {s[:400]}")
    diffs = []
    for f in sorted(p for p in now.rglob("*") if p.is_file() and ".claude" not in p.parts and "__pycache__" not in p.parts):
        rel = f.relative_to(now).as_posix()
        try:
            new = f.read_text(encoding="utf-8").splitlines()
            old = (orig / rel).read_text(encoding="utf-8").splitlines() if (orig / rel).exists() else []
        except UnicodeDecodeError:
            continue
        if new != old:
            diffs.append("".join(x + "\n" for x in difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}", lineterm="")))
    if orig.exists():
        diffs += [f"deleted: {f.relative_to(orig).as_posix()}\n" for f in sorted(orig.rglob("*"))
                  if f.is_file() and not (now / f.relative_to(orig)).exists()]
    text = (f"## Final response\n\n{result(events)['final']}\n\n## Tool calls ({len(calls)})\n\n" + "\n".join(calls)[:20000]
            + "\n\n## File changes\n\n" + ("".join(diffs)[:30000] or "(none)"))
    for name in OURS:
        text = text.replace(name, "[method]")
    return text


def grade_one(work, skill, arm, label):
    case = REPO / "skills" / skill / "evals" / EVALS[skill]
    criteria = [g.read_text(encoding="utf-8").split("---", 2)[2].strip() for g in sorted((case / "graders").glob("*.md"))]
    task = (
        "You are grading one run of an AI coding agent. Judge only from the evidence below; do not assume anything that is not shown.\n\n"
        f"The user's request was:\n\n> {eval_prompt(case)[0]}\n\n"
        "Criteria (each is pass or fail):\n" + "\n".join(f"{i}. {c}" for i, c in enumerate(criteria, 1))
        + f"\n\n# Run {label}\n\n{packet(work, skill, arm)}\n\n"
        'Answer with only a JSON object: {"criteria": [{"n": 1, "pass": true, "why": "one sentence"}, ...]}'
    )
    d = work / "grades" / f"{skill}-{label}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "packet.md").write_text(task, encoding="utf-8", newline="\n")
    p = subprocess.run([claude_bin(), "-p", "Grade the run described in packet.md, following its instructions. Read packet.md first.",
                        "--output-format", "json", "--max-turns", "3", "--allowedTools", "Read", "--no-session-persistence"],
                       cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=600)
    try:
        out = json.loads(p.stdout)
        verdict = json.loads(re.search(r"\{.*\}", out.get("result", ""), re.S).group(0))["criteria"]
    except (ValueError, AttributeError, KeyError):
        out, verdict = {}, []
    return {"skill": skill, "arm": arm, "label": label, "n": len(criteria), "criteria": verdict,
            "passed": sum(bool(c.get("pass")) for c in verdict), "cost": out.get("total_cost_usd")}


def grade(work, only):
    rng = random.Random(42)
    jobs = []
    for s in EVALS:
        labels = ["A", "B"]
        rng.shuffle(labels)  # shuffle for every skill, so the labels do not depend on the filter
        if (not only or s in only) and all(finished(read_events(work / "evals" / s / f"{a}.jsonl")) for a in ("with", "without")):
            jobs += [(s, "with", labels[0]), (s, "without", labels[1])]
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda a: grade_one(work, *a), jobs))
    save(work / "grades.json", res)
    for s in dict.fromkeys(r["skill"] for r in res):
        w, wo = (next(r for r in res if r["skill"] == s and r["arm"] == a) for a in ("with", "without"))
        print(f"{s:24} with {w['passed']}/{w['n']}  without {wo['passed']}/{wo['n']}")


# ---------- report

def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def report(work):
    trig, runs, grades = load(work / "triggers.json"), load(work / "evals.json"), load(work / "grades.json")
    cost = lambda rows: sum(r.get("cost") or 0 for r in rows)
    lines = ["# Agent evaluation report", ""]
    if trig:
        lines += ["## Triggering", "", f"{sum(r['ok'] for r in trig)} of {len(trig)} prompts fired the expected skill (or none).", "",
                  "| Expected | Lang | Fired | Result |", "|---|---|---|---|"]
        lines += [f"| {r['expected'] or '(none)'} | {r['lang']} | {', '.join(r['fired']) or '-'} | {'ok' if r['ok'] else '**wrong**'} |" for r in trig]
        lines.append("")
    if grades:
        by = {(r["skill"], r["arm"]): r for r in grades}
        skills = list(dict.fromkeys(r["skill"] for r in grades))
        tw = sum(by[s, "with"]["passed"] for s in skills)
        two = sum(by[s, "without"]["passed"] for s in skills)
        total = sum(by[s, "with"]["n"] for s in skills)
        lines += ["## Scenarios, with the skill vs without, blind grading", "",
                  f"With the skill {tw}/{total}, without {two}/{total}.", "",
                  "| Skill | Scenario | With | Without |", "|---|---|---|---|"]
        for s in skills:
            w, wo = by[s, "with"], by[s, "without"]
            lines.append(f"| {s} | {EVALS[s]} | {w['passed']}/{w['n']} | {wo['passed']}/{wo['n']} |")
        lines += ["", "### Failed criteria", ""]
        for r in grades:
            for c in r["criteria"]:
                if not c.get("pass"):
                    lines.append(f"- {r['skill']} ({r['arm']}), criterion {c.get('n')}: {c.get('why', '')}")
        lines.append("")
    lines += ["## Cost", "", f"Triggers ${cost(trig):.2f}, eval runs ${cost(runs):.2f}, grading ${cost(grades):.2f}.", "",
              "One run per arm and an LLM grader: read differences as signals, not proof.", ""]
    (work / "report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["triggers", "evals", "grade", "report", "all"])
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--skills", default="", help="comma-separated skill names (default: all)")
    a = ap.parse_args()
    only = {s.strip() for s in a.skills.split(",") if s.strip()}
    unknown = only - set(OURS)
    if unknown:
        sys.exit(f"unknown skills: {', '.join(sorted(unknown))}")
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if a.mode in ("triggers", "all"):
        triggers(work, only)
    if a.mode in ("evals", "all"):
        evals(work, only)
    if a.mode in ("grade", "all"):
        grade(work, only)
    report(work)


if __name__ == "__main__":
    main()
